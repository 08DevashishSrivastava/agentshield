"""Bounded multi-hop graph traversal detecting security risks across AgentShield entities."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from typing import Dict, List, Set, Tuple

import networkx as nx

from fastapi_backend.schemas.models import GraphPath, MultiHopFinding, Severity

_SEV_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _risk_id(project_id: str, scan_id: str, kind: str, signature: str) -> str:
    digest = hashlib.sha256(f"{project_id}|{scan_id}|{kind}|{signature}".encode("utf-8")).hexdigest()[:14]
    return f"mh:{kind}:{digest}"


def _max_severity(severities: List[str], default: Severity = "medium") -> Severity:
    if not severities:
        return default
    best = min(severities, key=lambda s: _SEV_RANK.get(s, 4))
    return best if best in _SEV_RANK else default  # type: ignore[return-value]


class MultiHopAnalyzer:
    """Runs bounded BFS/NetworkX detections over a project/scan-isolated subgraph."""

    def analyze(
        self,
        graph: nx.MultiDiGraph,
        *,
        project_id: str,
        scan_id: str,
        max_depth: int = 4,
        max_results: int = 100,
        timeout_seconds: float = 15.0,
    ) -> Tuple[List[MultiHopFinding], float, bool]:
        start_time = time.perf_counter()
        deadline = start_time + timeout_seconds
        findings: List[MultiHopFinding] = []
        seen_ids: Set[str] = set()
        truncated = False

        def _should_stop() -> bool:
            nonlocal truncated
            if len(findings) >= max_results or time.perf_counter() >= deadline:
                truncated = True
                return True
            return False

        def _add(item: MultiHopFinding) -> None:
            if item.risk_id in seen_ids:
                return
            if len(findings) >= max_results:
                return
            seen_ids.add(item.risk_id)
            findings.append(item)

        def _nodes_by_label(label: str) -> List[str]:
            return [nid for nid, attrs in graph.nodes(data=True) if attrs.get("label") == label]

        def _vulns_for(nid: str) -> List[str]:
            res: List[str] = []
            for _, nbr, attrs in graph.out_edges(nid, data=True):
                if attrs.get("rel_type") == "HAS_VULNERABILITY" and graph.nodes[nbr].get("label") == "Vulnerability":
                    res.append(nbr)
            return res

        def _evidence_for_vulns(vids: List[str]) -> List[str]:
            ev: List[str] = []
            for vid in vids[:8]:
                vattrs = graph.nodes.get(vid, {})
                file_ref = vattrs.get("file", "")
                line = vattrs.get("line", 0)
                title = vattrs.get("title", vid)
                ev.append(f"{file_ref}:{line} — {title}" if file_ref else title)
                for _, nbr, attrs in graph.out_edges(vid, data=True):
                    if attrs.get("rel_type") == "SUPPORTED_BY" and graph.nodes[nbr].get("label") == "Evidence":
                        snip = str(graph.nodes[nbr].get("snippet", "")).strip()
                        if snip and snip not in ev:
                            ev.append(snip[:200])
            return ev[:10]

        agents = _nodes_by_label("Agent")
        mcp_servers = _nodes_by_label("MCPServer")
        resources = _nodes_by_label("Resource")
        packages = _nodes_by_label("Package")
        permissions = _nodes_by_label("Permission")
        policies = _nodes_by_label("SecurityPolicy")
        config_files = _nodes_by_label("ConfigFile")

        # 1. Excessive permission exposure (Agent -> Permission(wildcard/unrestricted) -> Resource)
        for aid in agents:
            if _should_stop():
                break
            a_attrs = graph.nodes[aid]
            a_name = str(a_attrs.get("name", aid))
            is_unrestricted = bool(a_attrs.get("unrestricted"))
            perm_nbrs = [
                t for _, t, e in graph.out_edges(aid, data=True)
                if e.get("rel_type") == "HAS_PERMISSION" and graph.nodes[t].get("label") == "Permission"
            ]
            wildcard_perms = [p for p in perm_nbrs if graph.nodes[p].get("is_wildcard")]
            if is_unrestricted or wildcard_perms:
                vuln_ids = _vulns_for(aid)
                connected_resources: List[str] = []
                for p in wildcard_perms:
                    for _, r, e in graph.out_edges(p, data=True):
                        if e.get("rel_type") == "CAN_ACCESS" and graph.nodes[r].get("label") == "Resource":
                            connected_resources.append(r)
                status = "confirmed_config_risk" if a_attrs.get("is_active_runtime") else "potential_exposure"
                sevs = [str(graph.nodes[v].get("severity", "high")) for v in vuln_ids] or ["high"]
                sev = _max_severity(sevs, "high")
                _add(
                    MultiHopFinding(
                        risk_id=_risk_id(project_id, scan_id, "excessive_perm", aid),
                        detection_type="excessive_permission_exposure",
                        title=f"Excessive permission exposure on agent '{a_name}'",
                        description=(
                            f"Agent '{a_name}' has unrestricted or wildcard permissions "
                            f"({len(wildcard_perms)} wildcard entries) and reaches "
                            f"{len(set(connected_resources))} sensitive/broad resource scopes."
                        ),
                        risk_status=status,
                        graph_path=GraphPath(
                            nodes=[aid] + wildcard_perms[:2] + connected_resources[:2],
                            relationships=["HAS_PERMISSION"] * min(2, len(wildcard_perms)) + ["CAN_ACCESS"] * min(2, len(connected_resources)),
                            node_labels=["Agent"] + ["Permission"] * min(2, len(wildcard_perms)) + ["Resource"] * min(2, len(connected_resources)),
                            summary=f"Agent({a_name}) -> Permission(wildcard) -> Resource",
                        ),
                        related_vulnerabilities=vuln_ids[:15],
                        affected_agents=[aid],
                        affected_resources=list(dict.fromkeys(connected_resources))[:10],
                        severity=sev,
                        confidence=0.9 if is_unrestricted else 0.78,
                        supporting_evidence=_evidence_for_vulns(vuln_ids) or [f"{a_attrs.get('file', '')}: unrestricted={is_unrestricted}"],
                        recommended_action="Restrict agent frontmatter to an explicit least-privilege tools allowlist and remove wildcard permissions.",
                    )
                )

        # 2. Shared vulnerable MCP servers (Multiple Agents -> MCPServer -> Vulnerability)
        for mid in mcp_servers:
            if _should_stop():
                break
            m_attrs = graph.nodes[mid]
            m_name = str(m_attrs.get("name", mid))
            m_vulns = _vulns_for(mid)
            conn_agents = [
                s for s, _, e in graph.in_edges(mid, data=True)
                if e.get("rel_type") == "CONNECTS_TO" and graph.nodes[s].get("label") == "Agent"
            ]
            if m_vulns and len(conn_agents) >= 2:
                sevs = [str(graph.nodes[v].get("severity", "high")) for v in m_vulns]
                _add(
                    MultiHopFinding(
                        risk_id=_risk_id(project_id, scan_id, "shared_vuln_mcp", mid),
                        detection_type="shared_vulnerable_mcp_server",
                        title=f"Shared vulnerable MCP server '{m_name}' affects {len(conn_agents)} agents",
                        description=(
                            f"MCP server '{m_name}' has {len(m_vulns)} security finding(s) and is reachable "
                            f"by {len(conn_agents)} agents, amplifying blast radius."
                        ),
                        risk_status="potential_exposure",
                        graph_path=GraphPath(
                            nodes=[conn_agents[0], mid, m_vulns[0]],
                            relationships=["CONNECTS_TO", "HAS_VULNERABILITY"],
                            node_labels=["Agent", "MCPServer", "Vulnerability"],
                            summary=f"Agent -> CONNECTS_TO -> MCPServer({m_name}) -> HAS_VULNERABILITY",
                        ),
                        related_vulnerabilities=m_vulns[:15],
                        affected_agents=conn_agents[:20],
                        affected_servers=[mid],
                        severity=_max_severity(sevs, "high"),
                        confidence=0.82,
                        supporting_evidence=_evidence_for_vulns(m_vulns),
                        recommended_action=f"Harden or isolate MCP server '{m_name}', pin versions, and scope access to only agents that require it.",
                    )
                )

        # 3. Shared vulnerable dependencies (MCPServer A & B -> Package <- vulnerabilities)
        for pid in packages:
            if _should_stop():
                break
            p_attrs = graph.nodes[pid]
            p_name = str(p_attrs.get("name", pid))
            dependents = [
                s for s, _, e in graph.in_edges(pid, data=True)
                if e.get("rel_type") == "DEPENDS_ON"
            ]
            if len(dependents) >= 2 or (dependents and p_attrs.get("unpinned")):
                dep_vulns: List[str] = []
                for dep in dependents:
                    dep_vulns.extend(_vulns_for(dep))
                if dep_vulns or p_attrs.get("unpinned"):
                    sevs = [str(graph.nodes[v].get("severity", "medium")) for v in dep_vulns] or ["medium"]
                    _add(
                        MultiHopFinding(
                            risk_id=_risk_id(project_id, scan_id, "shared_dep", pid),
                            detection_type="shared_vulnerable_dependency",
                            title=f"Unpinned/shared dependency '{p_name}' across {len(dependents)} server(s)",
                            description=(
                                f"Package '{p_name}' ({p_attrs.get('ecosystem', 'unknown')}, version={p_attrs.get('version', 'unpinned')}) "
                                f"is referenced by {len(dependents)} MCP server(s) with {len(dep_vulns)} related finding(s)."
                            ),
                            risk_status="confirmed_config_risk" if p_attrs.get("unpinned") else "potential_exposure",
                            graph_path=GraphPath(
                                nodes=[dependents[0], pid] + (dependents[1:2] if len(dependents) > 1 else []),
                                relationships=["DEPENDS_ON"] + (["DEPENDS_ON"] if len(dependents) > 1 else []),
                                node_labels=[graph.nodes[dependents[0]].get("label", "MCPServer"), "Package"]
                                + ([graph.nodes[dependents[1]].get("label", "MCPServer")] if len(dependents) > 1 else []),
                                summary=f"MCPServer -> DEPENDS_ON -> Package({p_name})",
                            ),
                            related_vulnerabilities=list(dict.fromkeys(dep_vulns))[:15],
                            affected_servers=dependents[:15],
                            severity=_max_severity(sevs, "medium"),
                            confidence=0.85 if p_attrs.get("unpinned") else 0.72,
                            supporting_evidence=_evidence_for_vulns(dep_vulns) or [f"Package {p_name} version={p_attrs.get('version', 'unpinned')}"],
                            recommended_action=f"Pin an explicit immutable version for '{p_name}' and verify package provenance before deployment.",
                        )
                    )

        # 4. Security policy conflicts (allow Permission overlaps deny SecurityPolicy)
        deny_policies = [p for p in policies if graph.nodes[p].get("policy_type") == "deny_rule"]
        for perm_id in permissions:
            if _should_stop():
                break
            pm = graph.nodes[perm_id]
            if pm.get("effect") != "allow":
                continue
            p_tool = str(pm.get("tool", "")).lower()
            p_scope = str(pm.get("scope", "")).lower()
            for pol_id in deny_policies:
                pl = graph.nodes[pol_id]
                d_tool = str(pl.get("tool", "")).lower()
                d_scope = str(pl.get("scope", "")).lower()
                if p_tool == d_tool and (pm.get("is_wildcard") or p_scope == d_scope or d_scope in p_scope):
                    _add(
                        MultiHopFinding(
                            risk_id=_risk_id(project_id, scan_id, "policy_conflict", f"{perm_id}:{pol_id}"),
                            detection_type="security_policy_conflict",
                            title=f"Policy conflict between allow '{pm.get('name')}' and deny '{pl.get('name')}'",
                            description=(
                                f"Allow rule '{pm.get('name')}' overlaps with deny policy '{pl.get('name')}' "
                                f"for tool '{p_tool}', risking inconsistent enforcement."
                            ),
                            risk_status="confirmed_config_risk",
                            graph_path=GraphPath(
                                nodes=[perm_id, pol_id],
                                relationships=["CONFLICTS_WITH"],
                                node_labels=["Permission", "SecurityPolicy"],
                                summary=f"Permission({pm.get('name')}) <-> SecurityPolicy({pl.get('name')})",
                            ),
                            severity="high",
                            confidence=0.92,
                            supporting_evidence=[
                                f"Allow rule in {pm.get('file', 'settings.json')}: {pm.get('name')}",
                                f"Deny rule in {pl.get('file', 'settings.json')}: {pl.get('name')}",
                            ],
                            recommended_action="Narrow the allow permission scope so it cannot override or shadow explicit deny rules.",
                        )
                    )

        # 5. Sensitive resource exposure (Agent -> MCPServer/Permission -> high/critical Resource)
        undirected = graph.to_undirected()
        sensitive_res = [
            r for r in resources
            if float(graph.nodes[r].get("sensitivity_score", 0.0)) >= 0.8
        ]
        for rid in sensitive_res:
            if _should_stop():
                break
            r_attrs = graph.nodes[rid]
            r_name = str(r_attrs.get("name", rid))
            # Bounded BFS backwards from sensitive resource up to max_depth
            lengths = nx.single_source_shortest_path_length(undirected, rid, cutoff=min(max_depth, 3))
            reached_agents = [n for n in lengths if graph.nodes[n].get("label") == "Agent"]
            reached_servers = [n for n in lengths if graph.nodes[n].get("label") == "MCPServer"]
            reached_vulns = [n for n in lengths if graph.nodes[n].get("label") == "Vulnerability"]
            if reached_agents:
                sample_agent = reached_agents[0]
                try:
                    sp = nx.shortest_path(undirected, sample_agent, rid)
                except nx.NetworkXNoPath:
                    sp = [sample_agent, rid]
                sevs = [str(graph.nodes[v].get("severity", "high")) for v in reached_vulns] or ["high"]
                _add(
                    MultiHopFinding(
                        risk_id=_risk_id(project_id, scan_id, "sensitive_resource", rid),
                        detection_type="sensitive_resource_exposure",
                        title=f"Sensitive resource '{r_name}' exposed to {len(reached_agents)} agent(s)",
                        description=(
                            f"Resource '{r_name}' (sensitivity={r_attrs.get('sensitivity', 'high')}) is reachable "
                            f"within {max_depth} hops by {len(reached_agents)} agent(s) and {len(reached_servers)} MCP server(s)."
                        ),
                        risk_status="potential_exposure" if not reached_vulns else "confirmed_config_risk",
                        graph_path=GraphPath(
                            nodes=sp,
                            relationships=["PATH_STEP"] * max(0, len(sp) - 1),
                            node_labels=[str(graph.nodes[n].get("label", "")) for n in sp],
                            summary=" -> ".join(str(graph.nodes[n].get("name", n)) for n in sp),
                        ),
                        related_vulnerabilities=reached_vulns[:15],
                        affected_agents=reached_agents[:15],
                        affected_resources=[rid],
                        affected_servers=reached_servers[:10],
                        severity=_max_severity(sevs, "high"),
                        confidence=0.84,
                        supporting_evidence=_evidence_for_vulns(reached_vulns) or [f"Sensitive resource: {r_name}"],
                        recommended_action=f"Enforce strict least-privilege scoping or explicit deny/ask guards before accessing '{r_name}'.",
                    )
                )

        # 6. Connected configuration weaknesses (ConfigFile with multiple critical/high findings)
        for cid in config_files:
            if _should_stop():
                break
            c_attrs = graph.nodes[cid]
            c_vulns = _vulns_for(cid)
            severe = [v for v in c_vulns if graph.nodes[v].get("severity") in ("critical", "high")]
            if len(severe) >= 3:
                active = bool(c_attrs.get("is_active_runtime"))
                _add(
                    MultiHopFinding(
                        risk_id=_risk_id(project_id, scan_id, "config_cluster", cid),
                        detection_type="connected_configuration_weakness",
                        title=f"High-risk finding cluster in '{c_attrs.get('name')}' ({len(severe)} critical/high)",
                        description=(
                            f"Configuration file '{c_attrs.get('name')}' aggregates {len(severe)} critical/high "
                            f"vulnerabilities ({len(c_vulns)} total), creating compound exploitation paths."
                        ),
                        risk_status="confirmed_config_risk" if active else "potential_exposure",
                        graph_path=GraphPath(
                            nodes=[cid] + severe[:3],
                            relationships=["HAS_VULNERABILITY"] * min(3, len(severe)),
                            node_labels=["ConfigFile"] + ["Vulnerability"] * min(3, len(severe)),
                            summary=f"ConfigFile({c_attrs.get('name')}) -> {len(severe)} critical/high vulnerabilities",
                        ),
                        related_vulnerabilities=severe[:20],
                        severity=_max_severity([str(graph.nodes[v].get("severity", "high")) for v in severe], "high"),
                        confidence=0.91 if active else 0.7,
                        supporting_evidence=_evidence_for_vulns(severe),
                        recommended_action=f"Prioritize remediation of '{c_attrs.get('name')}' starting with critical secrets, injection, and permission issues.",
                    )
                )

        # 7. Multiple agents affected by the same rule/vulnerability class
        rule_to_agents: Dict[str, Set[str]] = defaultdict(set)
        rule_to_vulns: Dict[str, List[str]] = defaultdict(list)
        for aid in agents:
            for vid in _vulns_for(aid):
                rid = str(graph.nodes[vid].get("rule_id", ""))
                if rid:
                    rule_to_agents[rid].add(aid)
                    rule_to_vulns[rid].append(vid)
        for rule_id, ag_set in rule_to_agents.items():
            if _should_stop():
                break
            if len(ag_set) >= 2:
                vlist = list(dict.fromkeys(rule_to_vulns[rule_id]))
                sevs = [str(graph.nodes[v].get("severity", "high")) for v in vlist]
                _add(
                    MultiHopFinding(
                        risk_id=_risk_id(project_id, scan_id, "multi_agent_rule", rule_id),
                        detection_type="multi_agent_shared_vulnerability",
                        title=f"Rule '{rule_id}' affects {len(ag_set)} agents",
                        description=f"The same vulnerability pattern ({rule_id}) impacts {len(ag_set)} separate agent definitions.",
                        risk_status="confirmed_config_risk",
                        graph_path=GraphPath(
                            nodes=list(ag_set)[:2] + vlist[:1],
                            relationships=["HAS_VULNERABILITY"],
                            node_labels=["Agent", "Agent", "Vulnerability"],
                            summary=f"{len(ag_set)} Agents -> HAS_VULNERABILITY({rule_id})",
                        ),
                        related_vulnerabilities=vlist[:15],
                        affected_agents=sorted(ag_set)[:20],
                        severity=_max_severity(sevs, "high"),
                        confidence=0.89,
                        supporting_evidence=_evidence_for_vulns(vlist),
                        recommended_action=f"Apply a shared policy or template fix across all {len(ag_set)} affected agents for rule '{rule_id}'.",
                    )
                )

        findings.sort(key=lambda f: (_SEV_RANK.get(f.severity, 4), -f.confidence))
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return findings, elapsed_ms, truncated
