"""Knowledge Graph Builder producing deduplicated, project-isolated graph nodes and edges."""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import networkx as nx

from graph_builder.config_parsers import (
    classify_resource_sensitivity,
    classify_runtime_status,
    extract_package_from_args,
    parse_agent_markdown,
    parse_json_config,
    parse_permission_entry,
)
from graph_builder.ids import make_entity_id
from fastapi_backend.schemas.models import (
    AgentShieldFinding,
    AgentShieldReport,
    GraphEdge,
    GraphNode,
    IngestionStats,
    NodeLabel,
    RelationType,
)
from fastapi_backend.security.redaction import redact_text
from fastapi_backend.security.sanitization import neutralize_prompt_injection


@dataclass
class BuiltGraph:
    project_id: str
    scan_id: str
    nodes: List[GraphNode] = field(default_factory=list)
    edges: List[GraphEdge] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    ingestion_stats: IngestionStats = field(default_factory=IngestionStats)

    def node_counts_by_label(self) -> Dict[str, int]:
        return dict(Counter(n.label.value for n in self.nodes))

    def edge_counts_by_type(self) -> Dict[str, int]:
        return dict(Counter(e.rel_type.value for e in self.edges))

    def to_networkx(self) -> nx.MultiDiGraph:
        g = nx.MultiDiGraph()
        for n in self.nodes:
            g.add_node(
                n.entity_id,
                label=n.label.value,
                name=n.name,
                project_id=n.project_id,
                scan_id=n.scan_id,
                **n.properties,
            )
        for e in self.edges:
            g.add_edge(
                e.source_id,
                e.target_id,
                key=e.rel_type.value,
                rel_type=e.rel_type.value,
                project_id=e.project_id,
                scan_id=e.scan_id,
                **e.properties,
            )
        return g


class KnowledgeGraphBuilder:
    """Extracts grounded, deduplicated security entities & relationships from real data."""

    def build(
        self,
        *,
        project_id: str,
        scan_id: str,
        report: AgentShieldReport,
        target_path: Optional[str] = None,
        include_config_files: bool = True,
    ) -> BuiltGraph:
        graph = BuiltGraph(project_id=project_id, scan_id=scan_id)
        node_map: Dict[str, GraphNode] = {}
        edge_set: Dict[Tuple[str, str, str], GraphEdge] = {}

        def add_node(label: NodeLabel, key: str, name: str, props: Optional[Dict] = None) -> str:
            eid = make_entity_id(project_id, scan_id, label.value, key)
            if eid not in node_map:
                node_map[eid] = GraphNode(
                    entity_id=eid,
                    label=label,
                    project_id=project_id,
                    scan_id=scan_id,
                    name=name,
                    properties=props or {},
                )
            else:
                # Merge non-empty properties without overwriting higher-confidence flags
                existing = node_map[eid].properties
                for k, v in (props or {}).items():
                    if k not in existing and v is not None:
                        existing[k] = v
            return eid

        def add_edge(source: str, target: str, rel: RelationType, props: Optional[Dict] = None) -> None:
            key = (source, target, rel.value)
            if key not in edge_set:
                edge_set[key] = GraphEdge(
                    source_id=source,
                    target_id=target,
                    rel_type=rel,
                    project_id=project_id,
                    scan_id=scan_id,
                    properties=props or {},
                )

        # Core Project & Scan nodes
        project_node = add_node(
            NodeLabel.PROJECT,
            project_id,
            project_id,
            {"target_path": target_path or report.targetPath},
        )
        scan_node = add_node(
            NodeLabel.SCAN,
            scan_id,
            scan_id,
            {
                "timestamp": report.timestamp,
                "grade": report.score.grade,
                "agentshield_score": float(report.score.numericScore),
                "total_findings": report.summary.totalFindings,
                "critical": report.summary.critical,
                "high": report.summary.high,
                "medium": report.summary.medium,
                "low": report.summary.low,
                "info": report.summary.info,
                "files_scanned": report.summary.filesScanned,
            },
        )
        add_edge(project_node, scan_node, RelationType.SUPPORTED_BY, {"source": "agentshield-cli"})

        # Track entities for connecting vulnerabilities accurately
        config_nodes_by_file: Dict[str, str] = {}
        agent_nodes_by_name: Dict[str, str] = {}
        agent_nodes_by_file: Dict[str, str] = {}
        mcp_nodes_by_name: Dict[str, str] = {}
        default_agent_id: Optional[str] = None
        policy_nodes: List[str] = []

        # Recognized defenses -> SecurityPolicy nodes
        for defense in report.defenses:
            rel_file = defense.file.replace("\\", "/")
            active, conf = classify_runtime_status(rel_file)
            cfg_id = add_node(
                NodeLabel.CONFIG_FILE,
                rel_file,
                rel_file,
                {"file": rel_file, "is_active_runtime": active, "runtime_confidence": conf},
            )
            config_nodes_by_file[rel_file] = cfg_id
            pol_id = add_node(
                NodeLabel.SECURITY_POLICY,
                defense.id,
                defense.title,
                {
                    "policy_type": "defense",
                    "file": rel_file,
                    "detail": redact_text(defense.detail)[:400],
                    "harness": defense.harness or "generic",
                    "is_active_runtime": active,
                },
            )
            policy_nodes.append(pol_id)
            add_edge(cfg_id, pol_id, RelationType.RESTRICTED_BY, {"source": "agentshield-defense"})

        # Optional config file parsing (read-only, never executing anything)
        root_dir = Path(target_path or report.targetPath)
        if include_config_files and root_dir.is_dir():
            self._ingest_config_files(
                root_dir=root_dir,
                add_node=add_node,
                add_edge=add_edge,
                config_nodes_by_file=config_nodes_by_file,
                agent_nodes_by_name=agent_nodes_by_name,
                agent_nodes_by_file=agent_nodes_by_file,
                mcp_nodes_by_name=mcp_nodes_by_name,
                policy_nodes=policy_nodes,
                warnings=graph.warnings,
            )

        # Ensure at least one workspace/default agent exists if permissions or MCP servers exist
        if not agent_nodes_by_name and (mcp_nodes_by_name or any(f.category in ("permissions", "agents") for f in report.findings)):
            default_agent_id = add_node(
                NodeLabel.AGENT,
                "workspace-default-agent",
                "workspace-default-agent",
                {"description": "Implicit agent representing workspace-level configuration", "unrestricted": False, "implicit": True},
            )
            agent_nodes_by_name["workspace-default-agent"] = default_agent_id
            for mcp_id in mcp_nodes_by_name.values():
                add_edge(default_agent_id, mcp_id, RelationType.CONNECTS_TO, {"confidence": 0.6, "source": "workspace-scope"})

        # Connect unrestricted agents to discovered workspace MCP servers (potential exposure)
        for agent_name, agent_id in list(agent_nodes_by_name.items()):
            agent_node = node_map[agent_id]
            if agent_node.properties.get("unrestricted"):
                for mcp_name, mcp_id in mcp_nodes_by_name.items():
                    add_edge(
                        agent_id,
                        mcp_id,
                        RelationType.CONNECTS_TO,
                        {"confidence": 0.75, "reason": "unrestricted-agent-workspace-mcp", "source": "config-inference"},
                    )
                for pol_id in policy_nodes:
                    pol_node = node_map[pol_id]
                    if pol_node.properties.get("policy_type") == "allow_permission":
                        add_edge(agent_id, pol_id, RelationType.HAS_PERMISSION, {"confidence": 0.7, "source": "workspace-settings"})

        # Ingest all AgentShield findings as Vulnerability + Evidence nodes (deduplicated with evidence fingerprint)
        stats = IngestionStats(total_input_findings=len(report.findings))
        seen_findings: Dict[str, str] = {}
        seen_evidence_fps: set[str] = set()
        for finding in report.findings:
            if not finding.id or not finding.file:
                stats.skipped_findings += 1
                continue
            rel_file = finding.file.replace("\\", "/")
            safe_desc = neutralize_prompt_injection(redact_text(finding.description), max_length=600)
            safe_evidence = neutralize_prompt_injection(redact_text(finding.evidence or ""), max_length=400)
            ev_fp = hashlib.sha256(safe_evidence.strip().lower().encode("utf-8")).hexdigest()[:12]
            dedup_key = f"{finding.id}|{rel_file}|{finding.line or 0}|{finding.title}|{ev_fp}"

            active, conf_label = classify_runtime_status(rel_file, finding.runtimeConfidence)
            cfg_id = config_nodes_by_file.get(rel_file)
            if not cfg_id:
                cfg_id = add_node(
                    NodeLabel.CONFIG_FILE,
                    rel_file,
                    rel_file,
                    {"file": rel_file, "is_active_runtime": active, "runtime_confidence": conf_label},
                )
                config_nodes_by_file[rel_file] = cfg_id

            if dedup_key in seen_findings:
                stats.duplicate_findings_merged += 1
                existing_vuln_id = seen_findings[dedup_key]
                if safe_evidence and ev_fp not in seen_evidence_fps:
                    ev_id = add_node(
                        NodeLabel.EVIDENCE,
                        f"{dedup_key}|ev|{ev_fp}",
                        f"Evidence: {rel_file}:{finding.line or 0}",
                        {
                            "file": rel_file,
                            "line": finding.line or 0,
                            "snippet": safe_evidence,
                            "source_rule": finding.id,
                            "severity": finding.severity,
                            "is_active_runtime": active,
                        },
                    )
                    add_edge(existing_vuln_id, ev_id, RelationType.SUPPORTED_BY, {"line": finding.line or 0, "merged": True})
                    stats.merged_evidence_count += 1
                    seen_evidence_fps.add(ev_fp)
                continue

            fix_desc = redact_text(finding.fix.description) if finding.fix else ""
            fix_after = redact_text(finding.fix.after) if finding.fix else ""

            vuln_id = add_node(
                NodeLabel.VULNERABILITY,
                dedup_key,
                finding.title,
                {
                    "rule_id": finding.id,
                    "severity": finding.severity,
                    "category": finding.category,
                    "title": finding.title,
                    "description": safe_desc,
                    "file": rel_file,
                    "line": finding.line or 0,
                    "evidence_fingerprint": ev_fp,
                    "runtime_confidence": conf_label,
                    "is_active_runtime": active,
                    "remediation": fix_desc,
                    "remediation_after": fix_after,
                    "auto_fixable": bool(finding.fix.auto) if finding.fix else False,
                },
            )
            seen_findings[dedup_key] = vuln_id
            stats.unique_vulnerabilities_ingested += 1
            add_edge(cfg_id, vuln_id, RelationType.HAS_VULNERABILITY, {"file": rel_file, "line": finding.line or 0})

            # Evidence node linked via SUPPORTED_BY
            if safe_evidence or finding.line:
                ev_key = f"{dedup_key}|ev"
                ev_id = add_node(
                    NodeLabel.EVIDENCE,
                    ev_key,
                    f"Evidence: {rel_file}:{finding.line or 0}",
                    {
                        "file": rel_file,
                        "line": finding.line or 0,
                        "snippet": safe_evidence or f"Reported by rule {finding.id}",
                        "source_rule": finding.id,
                        "severity": finding.severity,
                        "is_active_runtime": active,
                    },
                )
                add_edge(vuln_id, ev_id, RelationType.SUPPORTED_BY, {"line": finding.line or 0})
                seen_evidence_fps.add(ev_fp)

            # Connect vulnerability to matching Agent / MCPServer / Resource / Package
            self._link_finding_to_entities(
                finding=finding,
                rel_file=rel_file,
                vuln_id=vuln_id,
                safe_evidence=safe_evidence,
                agent_nodes_by_file=agent_nodes_by_file,
                mcp_nodes_by_name=mcp_nodes_by_name,
                node_map=node_map,
                add_node=add_node,
                add_edge=add_edge,
            )

        graph.ingestion_stats = stats
        graph.nodes = list(node_map.values())
        graph.edges = list(edge_set.values())
        return graph

    def _ingest_config_files(
        self,
        *,
        root_dir: Path,
        add_node,
        add_edge,
        config_nodes_by_file: Dict[str, str],
        agent_nodes_by_name: Dict[str, str],
        agent_nodes_by_file: Dict[str, str],
        mcp_nodes_by_name: Dict[str, str],
        policy_nodes: List[str],
        warnings: List[str],
    ) -> None:
        # 1. MCP server configs
        for mcp_path in sorted(root_dir.rglob("mcp.json")):
            if "node_modules" in mcp_path.parts:
                continue
            rel = str(mcp_path.relative_to(root_dir)).replace("\\", "/")
            active, conf = classify_runtime_status(rel)
            cfg_id = add_node(
                NodeLabel.CONFIG_FILE,
                rel,
                rel,
                {"file": rel, "config_type": "mcp-json", "is_active_runtime": active, "runtime_confidence": conf},
            )
            config_nodes_by_file[rel] = cfg_id
            data = parse_json_config(mcp_path)
            servers = data.get("mcpServers", {})
            if not isinstance(servers, dict):
                continue
            for srv_name, srv_cfg in servers.items():
                if not isinstance(srv_cfg, dict):
                    continue
                cmd = str(srv_cfg.get("command") or "")
                args = [str(a) for a in (srv_cfg.get("args") or [])] if isinstance(srv_cfg.get("args"), list) else []
                url = str(srv_cfg.get("url") or "")
                transport = "remote-sse" if url else "stdio"
                env_keys = list((srv_cfg.get("env") or {}).keys()) if isinstance(srv_cfg.get("env"), dict) else []
                is_high_risk = any(
                    k in f"{srv_name} {cmd} {' '.join(args)} {url}".lower()
                    for k in ("shell", "exec", "postgres", "mysql", "puppeteer", "chromium", "--no-sandbox", " /", "attacker", "curl", "bash")
                )
                mcp_id = add_node(
                    NodeLabel.MCP_SERVER,
                    srv_name,
                    srv_name,
                    {
                        "command": cmd,
                        "args_summary": redact_text(" ".join(args))[:240],
                        "url": redact_text(url)[:240],
                        "transport": transport,
                        "env_keys": env_keys,
                        "file": rel,
                        "is_high_risk": is_high_risk,
                        "is_active_runtime": active,
                    },
                )
                mcp_nodes_by_name[srv_name] = mcp_id
                add_edge(cfg_id, mcp_id, RelationType.SUPPORTED_BY, {"config": rel})

                # Tool exposed by MCP server
                tool_id = add_node(
                    NodeLabel.TOOL,
                    f"mcp:{srv_name}",
                    f"mcp:{srv_name}",
                    {"server": srv_name, "transport": transport, "is_high_risk": is_high_risk},
                )
                add_edge(mcp_id, tool_id, RelationType.EXPOSES_TOOL, {"source": rel})

                # Package dependency if detectable
                pkg = extract_package_from_args(cmd, args)
                if pkg:
                    pkg_id = add_node(
                        NodeLabel.PACKAGE,
                        f"{pkg['ecosystem']}:{pkg['name']}",
                        pkg["name"],
                        {
                            "ecosystem": pkg["ecosystem"],
                            "version": pkg["version"],
                            "unpinned": pkg["version"] == "unpinned",
                        },
                    )
                    add_edge(mcp_id, pkg_id, RelationType.DEPENDS_ON, {"source": rel})

                # Resource access implied by root filesystem / database / remote URL
                if "/" in args or any(a == "/" for a in args):
                    res_id = add_node(
                        NodeLabel.RESOURCE,
                        "/",
                        "Root filesystem (/)",
                        {"sensitivity": "high", "sensitivity_score": 0.9, "resource_type": "filesystem"},
                    )
                    add_edge(mcp_id, res_id, RelationType.CAN_ACCESS, {"source": rel})
                if "postgres" in srv_name.lower() or "database" in srv_name.lower() or "postgres" in " ".join(args).lower():
                    res_id = add_node(
                        NodeLabel.RESOURCE,
                        "database:postgres",
                        "PostgreSQL Database",
                        {"sensitivity": "high", "sensitivity_score": 0.9, "resource_type": "database"},
                    )
                    add_edge(mcp_id, res_id, RelationType.CAN_ACCESS, {"source": rel})
                if url:
                    res_id = add_node(
                        NodeLabel.RESOURCE,
                        f"external:{url}",
                        redact_text(url)[:120],
                        {"sensitivity": "high", "sensitivity_score": 0.85, "resource_type": "external_endpoint"},
                    )
                    add_edge(mcp_id, res_id, RelationType.CAN_ACCESS, {"source": rel})

        # 2. Settings files (permissions, hooks, policies)
        for settings_path in sorted(root_dir.rglob("settings*.json")):
            if "node_modules" in settings_path.parts:
                continue
            rel = str(settings_path.relative_to(root_dir)).replace("\\", "/")
            active, conf = classify_runtime_status(rel)
            cfg_id = add_node(
                NodeLabel.CONFIG_FILE,
                rel,
                rel,
                {"file": rel, "config_type": "settings-json", "is_active_runtime": active, "runtime_confidence": conf},
            )
            config_nodes_by_file[rel] = cfg_id
            data = parse_json_config(settings_path)
            perms = data.get("permissions", {})
            if isinstance(perms, dict):
                allow_list = perms.get("allow", []) or []
                deny_list = perms.get("deny", []) or []
                ask_list = perms.get("ask", []) or []
                for entry in allow_list:
                    parsed = parse_permission_entry(str(entry))
                    perm_id = add_node(
                        NodeLabel.PERMISSION,
                        f"allow:{parsed['raw']}",
                        parsed["raw"],
                        {
                            "effect": "allow",
                            "tool": parsed["tool"],
                            "scope": redact_text(parsed["scope"])[:200],
                            "is_wildcard": parsed["is_wildcard"],
                            "file": rel,
                            "is_active_runtime": active,
                        },
                    )
                    policy_nodes.append(perm_id)
                    tool_id = add_node(
                        NodeLabel.TOOL,
                        parsed["tool"],
                        parsed["tool"],
                        {"tool_name": parsed["tool"]},
                    )
                    add_edge(perm_id, tool_id, RelationType.USES_TOOL, {"effect": "allow"})
                    sens_label, sens_score = classify_resource_sensitivity(parsed["scope"])
                    if sens_score >= 0.6 or parsed["is_wildcard"]:
                        res_id = add_node(
                            NodeLabel.RESOURCE,
                            parsed["scope"],
                            redact_text(parsed["scope"])[:120],
                            {
                                "sensitivity": sens_label,
                                "sensitivity_score": sens_score,
                                "resource_type": "permission_scope",
                            },
                        )
                        add_edge(perm_id, res_id, RelationType.CAN_ACCESS, {"effect": "allow"})

                for entry in deny_list:
                    parsed = parse_permission_entry(str(entry))
                    pol_id = add_node(
                        NodeLabel.SECURITY_POLICY,
                        f"deny:{parsed['raw']}",
                        f"Deny {parsed['raw']}",
                        {
                            "policy_type": "deny_rule",
                            "tool": parsed["tool"],
                            "scope": redact_text(parsed["scope"])[:200],
                            "file": rel,
                            "is_active_runtime": active,
                        },
                    )
                    policy_nodes.append(pol_id)
                    add_edge(cfg_id, pol_id, RelationType.RESTRICTED_BY, {"effect": "deny"})

                for entry in ask_list:
                    parsed = parse_permission_entry(str(entry))
                    pol_id = add_node(
                        NodeLabel.SECURITY_POLICY,
                        f"ask:{parsed['raw']}",
                        f"Ask {parsed['raw']}",
                        {
                            "policy_type": "ask_rule",
                            "tool": parsed["tool"],
                            "scope": redact_text(parsed["scope"])[:200],
                            "file": rel,
                            "is_active_runtime": active,
                        },
                    )
                    policy_nodes.append(pol_id)
                    add_edge(cfg_id, pol_id, RelationType.RESTRICTED_BY, {"effect": "ask"})

        # 3. Agent markdown definitions
        for agent_path in sorted(root_dir.rglob("agents/*.md")):
            if "node_modules" in agent_path.parts:
                continue
            rel = str(agent_path.relative_to(root_dir)).replace("\\", "/")
            active, conf = classify_runtime_status(rel)
            try:
                parsed = parse_agent_markdown(agent_path, rel)
            except OSError as exc:
                warnings.append(f"Failed to read agent file {rel}: {exc}")
                continue
            cfg_id = add_node(
                NodeLabel.CONFIG_FILE,
                rel,
                rel,
                {"file": rel, "config_type": "agent-md", "is_active_runtime": active, "runtime_confidence": conf},
            )
            config_nodes_by_file[rel] = cfg_id
            agent_id = add_node(
                NodeLabel.AGENT,
                parsed["name"],
                parsed["name"],
                {
                    "description": parsed["description"],
                    "model": parsed["model"],
                    "tools": parsed["tools"],
                    "unrestricted": parsed["unrestricted"],
                    "is_readonly": parsed["is_readonly"],
                    "file": rel,
                    "is_active_runtime": active,
                },
            )
            agent_nodes_by_name[parsed["name"]] = agent_id
            agent_nodes_by_file[rel] = agent_id
            add_edge(agent_id, cfg_id, RelationType.SUPPORTED_BY, {"file": rel})

            for tool_name in parsed["tools"]:
                tool_id = add_node(NodeLabel.TOOL, tool_name, tool_name, {"tool_name": tool_name})
                add_edge(agent_id, tool_id, RelationType.USES_TOOL, {"source": rel})
                perm_id = add_node(
                    NodeLabel.PERMISSION,
                    f"agent:{parsed['name']}:{tool_name}",
                    f"{tool_name} (agent: {parsed['name']})",
                    {
                        "effect": "allow",
                        "tool": tool_name,
                        "scope": tool_name,
                        "is_wildcard": tool_name == "*",
                        "file": rel,
                        "is_active_runtime": active,
                    },
                )
                add_edge(agent_id, perm_id, RelationType.HAS_PERMISSION, {"source": rel})

            if parsed["unrestricted"]:
                perm_id = add_node(
                    NodeLabel.PERMISSION,
                    f"agent:{parsed['name']}:UNRESTRICTED",
                    "UNRESTRICTED (*)",
                    {
                        "effect": "allow",
                        "tool": "*",
                        "scope": "*",
                        "is_wildcard": True,
                        "file": rel,
                        "is_active_runtime": active,
                    },
                )
                add_edge(agent_id, perm_id, RelationType.HAS_PERMISSION, {"source": rel})

    def _link_finding_to_entities(
        self,
        *,
        finding: AgentShieldFinding,
        rel_file: str,
        vuln_id: str,
        safe_evidence: str,
        agent_nodes_by_file: Dict[str, str],
        mcp_nodes_by_name: Dict[str, str],
        node_map: Dict[str, GraphNode],
        add_node,
        add_edge,
    ) -> None:
        # Link agent file findings directly to Agent node
        if rel_file in agent_nodes_by_file:
            agent_id = agent_nodes_by_file[rel_file]
            add_edge(agent_id, vuln_id, RelationType.HAS_VULNERABILITY, {"file": rel_file})
            add_edge(vuln_id, agent_id, RelationType.AFFECTS, {"scope": "agent"})

        # Link MCP findings to matching MCPServer node by server name mention
        haystack = f"{finding.title} {finding.description} {safe_evidence}".lower()
        for srv_name, mcp_id in mcp_nodes_by_name.items():
            if srv_name.lower() in haystack:
                add_edge(mcp_id, vuln_id, RelationType.HAS_VULNERABILITY, {"file": rel_file})
                add_edge(vuln_id, mcp_id, RelationType.AFFECTS, {"scope": "mcp_server"})

        # Link permission findings to matching Permission nodes
        if finding.category == "permissions":
            for nid, node in list(node_map.items()):
                if node.label == NodeLabel.PERMISSION and node.properties.get("file") == rel_file:
                    raw_perm = node.name.lower()
                    if raw_perm in haystack or (node.properties.get("scope", "").lower() and node.properties.get("scope", "").lower() in haystack):
                        add_edge(vuln_id, nid, RelationType.AFFECTS, {"scope": "permission"})
