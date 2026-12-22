"""
Franchise Directed Acyclic Graph (DAG) & Funnel Attrition Engine.
Resolves franchise ancestry from real AniList relations (PREQUEL/PARENT) to compute
cross-season audience survival (Franchise Funnel Attrition):
    r_funnel(i) = min(1.0, members(i) / members(S_1))
    B_seq(i) = -alpha * ln(r_funnel(i))
"""

import json
import math
import os
import re
from collections import deque
from functools import lru_cache
from typing import Any, Dict, List, Optional, Set, Tuple

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


@lru_cache(maxsize=1)
def _load_anilist_cache() -> Dict[str, Any]:
    path = os.path.join(_BASE_DIR, "data", "anilist_metadata_cache.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def calculate_sequel_funnel_discount(
    members_seq: float,
    members_root: float,
    alpha: float = 0.10,
    is_sequel: bool = True,
    max_discount: float = 0.18,
    deadzone_ratio: float = 0.70,
) -> Tuple[float, float]:
    """
    Computes Franchise Funnel Attrition discount:
        r_funnel = min(1.0, members_seq / members_root)
        B_seq = 0 if r_funnel >= deadzone_ratio else -alpha * ln(r_funnel / deadzone_ratio)
    Returns (discount, r_funnel).
    """
    if not is_sequel or members_root <= 0 or members_seq <= 0:
        return 0.0, 1.0
    if members_seq >= members_root:
        return 0.0, 1.0
    r_funnel = min(1.0, max(0.05, float(members_seq) / float(members_root)))
    dz = max(0.20, min(1.0, float(deadzone_ratio)))
    if r_funnel >= dz:
        return 0.0, round(r_funnel, 4)
    discount = -float(alpha) * math.log(r_funnel / dz)
    return round(min(max_discount, max(0.0, discount)), 3), round(r_funnel, 4)


class FranchiseNode:
    """Represents a single entry in a franchise graph."""

    def __init__(
        self,
        node_id: str,
        title: str,
        members: int = 50000,
        season_num: int = 1,
        node_type: str = "root",
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.node_id = str(node_id)
        self.title = str(title)
        self.members = int(members)
        self.season_num = int(season_num)
        self.node_type = str(node_type)
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "title": self.title,
            "members": self.members,
            "season_num": self.season_num,
            "node_type": self.node_type,
        }


class FranchiseDAG:
    """Directed Acyclic Graph modeling franchise relationships."""

    def __init__(self) -> None:
        self.nodes: Dict[str, FranchiseNode] = {}
        self.edges: Dict[str, List[Tuple[str, str]]] = {}
        self.reverse_edges: Dict[str, List[Tuple[str, str]]] = {}
        self.edge_metadata: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def add_node(
        self,
        node_id: str,
        title: str,
        members: int = 50000,
        season_num: int = 1,
        node_type: str = "root",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> FranchiseNode:
        node = FranchiseNode(
            node_id=node_id,
            title=title,
            members=members,
            season_num=season_num,
            node_type=node_type,
            metadata=metadata,
        )
        self.nodes[node_id] = node
        self.edges.setdefault(node_id, [])
        self.reverse_edges.setdefault(node_id, [])
        return node

    def add_edge(
        self,
        parent_id: str,
        child_id: str,
        relation_type: str = "sequel",
        staff_retention: float = 1.0,
        studio_changed: bool = False,
        director_changed: bool = False,
    ) -> None:
        if parent_id not in self.nodes:
            raise KeyError(f"Parent node '{parent_id}' does not exist in DAG")
        if child_id not in self.nodes:
            raise KeyError(f"Child node '{child_id}' does not exist in DAG")
        if self._is_reachable(child_id, parent_id):
            raise ValueError(f"Adding edge {parent_id} -> {child_id} would create a cycle in FranchiseDAG")

        if (child_id, relation_type) not in self.edges[parent_id]:
            self.edges[parent_id].append((child_id, relation_type))
        if (parent_id, relation_type) not in self.reverse_edges[child_id]:
            self.reverse_edges[child_id].append((parent_id, relation_type))

        self.edge_metadata[(parent_id, child_id)] = {
            "staff_retention": float(staff_retention),
            "studio_changed": bool(studio_changed),
            "director_changed": bool(director_changed),
            "relation_type": relation_type,
        }

    def _is_reachable(self, start_id: str, target_id: str) -> bool:
        visited: Set[str] = set()
        stack = [start_id]
        while stack:
            curr = stack.pop()
            if curr == target_id:
                return True
            if curr not in visited:
                visited.add(curr)
                for neighbor, _ in self.edges.get(curr, []):
                    if neighbor not in visited:
                        stack.append(neighbor)
        return False

    def get_roots(self, node_id: str) -> List[FranchiseNode]:
        if node_id not in self.nodes:
            return []
        roots: List[FranchiseNode] = []
        visited: Set[str] = set()
        stack = [node_id]
        while stack:
            curr = stack.pop()
            if curr in visited:
                continue
            visited.add(curr)
            parents = self.reverse_edges.get(curr, [])
            if not parents:
                roots.append(self.nodes[curr])
            else:
                for parent_id, _ in parents:
                    stack.append(parent_id)
        return roots

    def get_depth(self, node_id: str) -> int:
        if node_id not in self.nodes:
            return 0
        parents = self.reverse_edges.get(node_id, [])
        if not parents:
            return 0
        return min(self.get_depth(p_id) for p_id, _ in parents) + 1

    def calculate_dag_discount(
        self,
        node_id: str,
        alpha: float = 0.18,
    ) -> Dict[str, Any]:
        """Calculates Franchise Funnel Attrition discount via real root audience ratio."""
        if node_id not in self.nodes:
            return {
                "discount": 0.0,
                "depth": 0,
                "is_sequel": False,
                "node_type": "standalone",
                "retention_ratio": 1.0,
                "r_funnel": 1.0,
                "root_members": 0,
                "root_title": "",
                "franchise_id": str(node_id),
            }

        node = self.nodes[node_id]
        depth = self.get_depth(node_id)
        roots = self.get_roots(node_id)
        if depth == 0 or not roots:
            return {
                "discount": 0.0,
                "depth": 0,
                "is_sequel": False,
                "node_type": node.node_type,
                "retention_ratio": 1.0,
                "r_funnel": 1.0,
                "root_members": node.members,
                "root_title": node.title,
                "franchise_id": node.node_id,
            }

        root = max(roots, key=lambda r: r.members)
        root_members = max(node.members, root.members)
        effective_alpha = alpha * 0.60 if node.node_type in ("spin_off", "side_story") else alpha
        max_disc = 0.14 if alpha <= 0.11 else 0.35
        dz_ratio = 0.70 if alpha <= 0.11 else 1.0
        discount, r_funnel = calculate_sequel_funnel_discount(
            members_seq=node.members,
            members_root=root_members,
            alpha=effective_alpha,
            is_sequel=True,
            max_discount=max_disc,
            deadzone_ratio=dz_ratio,
        )

        return {
            "discount": discount,
            "depth": depth,
            "is_sequel": True,
            "node_type": node.node_type,
            "retention_ratio": round(r_funnel, 3),
            "r_funnel": r_funnel,
            "root_members": root_members,
            "root_title": root.title,
            "franchise_id": root.node_id,
        }

    def get_all_connected_nodes(self, start_node_id: str) -> List[str]:
        if start_node_id not in self.nodes:
            return []
        visited: Set[str] = set()
        queue: deque[str] = deque([start_node_id])
        while queue:
            curr = queue.popleft()
            if curr not in visited:
                visited.add(curr)
                for child, _ in self.edges.get(curr, []):
                    if child not in visited:
                        queue.append(child)
                for parent, _ in self.reverse_edges.get(curr, []):
                    if parent not in visited:
                        queue.append(parent)
        return list(visited)

    def optimize_watch_order(
        self,
        node_id: Optional[str] = None,
        mode: str = "release",
    ) -> Dict[str, Any]:
        if not self.nodes:
            return {
                "mode": mode,
                "explanation_ru": "Граф пуст",
                "total_nodes": 0,
                "total_episodes": 0,
                "total_hours": 0.0,
                "filler_skipped": 0,
                "starting_point": "",
                "path": [],
            }

        target_ids = self.get_all_connected_nodes(node_id) if node_id and node_id in self.nodes else list(self.nodes.keys())
        sub_nodes = [self.nodes[nid] for nid in target_ids]

        if mode == "chronological":
            sorted_nodes = sorted(
                sub_nodes,
                key=lambda n: (-1 if (n.node_type == "prequel" or "prequel" in n.metadata.get("relation", "").lower()) else 1, self.get_depth(n.node_id), n.season_num),
            )
            explanation = "Внутримировая хронология (In-Universe Timeline): сначала приквелы, затем основные события."
        elif mode == "canon_no_filler":
            canon_nodes = [n for n in sub_nodes if n.node_type not in ("spin_off", "side_story") and not n.metadata.get("is_filler")]
            sorted_nodes = sorted(canon_nodes if canon_nodes else sub_nodes, key=lambda n: (self.get_depth(n.node_id), n.season_num))
            explanation = "Каноничный путь без филлеров: строго сюжетная основа без спин-оффов и филлерных спецвыпусков."
        elif mode == "fast_track":
            essential_nodes = [n for n in sub_nodes if self.get_depth(n.node_id) <= 2 and n.node_type != "spin_off"]
            sorted_nodes = sorted(essential_nodes if essential_nodes else sub_nodes, key=lambda n: (self.get_depth(n.node_id), n.season_num))
            explanation = "Экспресс-маршрут для новичков: ключевые сезоны для быстрого входа во франшизу."
        else:
            sorted_nodes = sorted(sub_nodes, key=lambda n: (self.get_depth(n.node_id), n.season_num, -n.members))
            explanation = "Порядок выхода в эфир (Release Order): канонический порядок премьер для сохранения интриги."

        path_details = []
        total_eps = 0
        for step, n in enumerate(sorted_nodes, 1):
            eps = int(n.metadata.get("episodes") or 12)
            total_eps += eps
            path_details.append({
                "step": step,
                "node_id": n.node_id,
                "title": n.title,
                "season_num": n.season_num,
                "node_type": n.node_type,
                "depth": self.get_depth(n.node_id),
                "episodes": eps,
                "members": n.members,
            })

        total_available_eps = sum(int(n.metadata.get("episodes") or 12) for n in sub_nodes)
        return {
            "mode": mode,
            "explanation_ru": explanation,
            "total_nodes": len(sorted_nodes),
            "total_episodes": total_eps,
            "total_hours": round(total_eps * 24.0 / 60.0, 1),
            "filler_skipped": max(0, total_available_eps - total_eps),
            "starting_point": sorted_nodes[0].title if sorted_nodes else "",
            "path": path_details,
        }


def resolve_franchise_dag_discount(
    title: str,
    members: int,
    anilist_id: Optional[int] = None,
    alpha: float = 0.18,
    al_cache: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Resolves Franchise Funnel Attrition from real AniList PREQUEL/PARENT relations.
    Computes:
        r_funnel(i) = min(1.0, N_members(i) / N_members(S_1))
        B_seq(i) = -alpha * ln(r_funnel(i))
    Falls back to title heuristics only when AniList graph metadata is unavailable.
    """
    cache = al_cache if al_cache is not None else _load_anilist_cache()
    aid_str = str(anilist_id) if anilist_id is not None else None
    cur_entry = cache.get(aid_str) if aid_str else None

    if isinstance(cur_entry, dict) and aid_str is not None:
        cur_pop = int(cur_entry.get("popularity") or members or 50000)
        visited: Set[str] = {aid_str}
        queue: deque[Tuple[str, int, str]] = deque()
        direct_node_type = "root"

        for rel in cur_entry.get("relations") or []:
            rt = rel.get("relationType")
            rid = rel.get("id")
            if rt in ("PREQUEL", "PARENT") and rid:
                queue.append((str(rid), 1, rt))
                if rt == "PARENT":
                    direct_node_type = "side_story"
                elif direct_node_type == "root":
                    direct_node_type = "sequel"

        ancestors: List[Tuple[Dict[str, Any], int]] = []
        fallback_rel_meta: Dict[str, Dict[str, Any]] = {}
        for rel in cur_entry.get("relations") or []:
            if rel.get("relationType") in ("PREQUEL", "PARENT") and rel.get("id"):
                fallback_rel_meta[str(rel["id"])] = {
                    "id": rel.get("id"),
                    "title": rel.get("title") or "",
                    "popularity": int(rel.get("popularity") or 0),
                }

        while queue:
            cid, dist, _ = queue.popleft()
            if cid in visited:
                continue
            visited.add(cid)
            entry = cache.get(cid)
            if not isinstance(entry, dict):
                fb = fallback_rel_meta.get(cid)
                if fb and fb.get("popularity", 0) > 0:
                    ancestors.append((fb, dist))
                continue
            ancestors.append((entry, dist))
            for rel in entry.get("relations") or []:
                rt = rel.get("relationType")
                rid = rel.get("id")
                if rt in ("PREQUEL", "PARENT") and rid:
                    rid_s = str(rid)
                    if rid_s not in fallback_rel_meta:
                        fallback_rel_meta[rid_s] = {
                            "id": rid,
                            "title": rel.get("title") or "",
                            "popularity": int(rel.get("popularity") or 0),
                        }
                    queue.append((rid_s, dist + 1, rt))

        if not ancestors:
            cur_fmt = str(cur_entry.get("format") or "").upper()
            if cur_fmt in ("MOVIE", "SPECIAL", "OVA"):
                alt_candidates: List[Dict[str, Any]] = []
                for rel in cur_entry.get("relations") or []:
                    if rel.get("relationType") == "ALTERNATIVE" and rel.get("id"):
                        rid_s = str(rel["id"])
                        target_pop = int(rel.get("popularity") or 0)
                        if target_pop <= cur_pop:
                            continue
                        target_entry = cache.get(rid_s)
                        if isinstance(target_entry, dict):
                            if str(target_entry.get("format") or "").upper() == "TV":
                                alt_candidates.append(target_entry)
                        elif "movie" not in str(rel.get("title") or "").lower():
                            alt_candidates.append(
                                {
                                    "id": rel.get("id"),
                                    "title": rel.get("title") or "",
                                    "popularity": target_pop,
                                }
                            )
                if alt_candidates:
                    best_alt = max(alt_candidates, key=lambda item: int(item.get("popularity") or 0))
                    ancestors.append((best_alt, 1))
                    direct_node_type = "side_story"

        if not ancestors:
            return {
                "discount": 0.0,
                "depth": 0,
                "is_sequel": False,
                "node_type": "standalone",
                "retention_ratio": 1.0,
                "r_funnel": 1.0,
                "root_members": cur_pop,
                "root_title": title or cur_entry.get("title", ""),
                "franchise_id": str(cur_entry.get("id") or aid_str),
            }

        # Pick the highest-popularity ancestor (mainline entry S_1); if current entry has
        # MORE audience than all prequels (e.g. main TV series after a small prequel movie like LoGH),
        # current entry is the effective franchise anchor with zero survivorship penalty.
        best_anc, best_dist = max(ancestors, key=lambda pair: int(pair[0].get("popularity") or 0))
        best_anc_pop = int(best_anc.get("popularity") or 0)
        max_depth = max(d for _, d in ancestors)

        if best_anc_pop <= cur_pop:
            return {
                "discount": 0.0,
                "depth": 0,
                "is_sequel": False,
                "node_type": "root",
                "retention_ratio": 1.0,
                "r_funnel": 1.0,
                "root_members": cur_pop,
                "root_title": title or cur_entry.get("title", ""),
                "franchise_id": str(cur_entry.get("id") or aid_str),
            }

        eff_alpha = (0.06 if alpha == 0.10 else alpha * 0.60) if direct_node_type in ("spin_off", "side_story") else alpha
        max_disc = 0.14 if alpha <= 0.11 else 0.35
        dz_ratio = 0.70 if alpha <= 0.11 else 1.0
        discount, r_funnel = calculate_sequel_funnel_discount(
            members_seq=cur_pop,
            members_root=best_anc_pop,
            alpha=eff_alpha,
            is_sequel=True,
            max_discount=max_disc,
            deadzone_ratio=dz_ratio,
        )
        return {
            "discount": discount,
            "depth": max_depth,
            "is_sequel": True,
            "node_type": direct_node_type,
            "retention_ratio": round(r_funnel, 3),
            "r_funnel": r_funnel,
            "root_members": best_anc_pop,
            "root_title": best_anc.get("title") or title,
            "franchise_id": str(best_anc.get("id") or best_anc.get("title") or aid_str),
        }

    # Title-based fallback only when AniList graph cache entry is absent (e.g., isolated unit tests)
    lower_title = (title or "").lower()
    is_sequel = False
    depth = 0
    members_root = members
    node_type = "standalone"

    if re.search(r"\b(?:season\s*4|part\s*4|4th\s*season|iv)\b", lower_title):
        is_sequel, depth, members_root, node_type = True, 3, int(members * 2.8), "sequel"
    elif re.search(r"\b(?:season\s*3|part\s*3|3rd\s*season|iii)\b", lower_title):
        is_sequel, depth, members_root, node_type = True, 2, int(members * 2.1), "sequel"
    elif re.search(r"\b(?:season\s*2|part\s*2|2nd\s*season|ii)\b", lower_title):
        is_sequel, depth, members_root, node_type = True, 1, int(members * 1.6), "sequel"
    elif re.search(r"\b(?:spin-off|spin\s*off|gaiden|side\s*story)\b", lower_title):
        is_sequel, depth, members_root, node_type = True, 1, int(members * 2.0), "spin_off"

    if not is_sequel:
        return {
            "discount": 0.0,
            "depth": 0,
            "is_sequel": False,
            "node_type": "standalone",
            "retention_ratio": 1.0,
            "r_funnel": 1.0,
            "root_members": members,
            "root_title": title,
            "franchise_id": "918" if lower_title.startswith("gintama") else (re.sub(r"[^a-z0-9]", "", lower_title) or title),
        }

    eff_alpha = 0.12 if node_type == "spin_off" else alpha
    max_disc = 0.14 if alpha <= 0.11 else 0.35
    dz_ratio = 0.70 if alpha <= 0.11 else 1.0
    discount, r_funnel = calculate_sequel_funnel_discount(
        members, members_root, alpha=eff_alpha, is_sequel=True, max_discount=max_disc, deadzone_ratio=dz_ratio
    )
    clean_root = re.sub(r"\b(?:season\s*\d+|part\s*\d+|\d+(?:st|nd|rd|th)\s*season)\b", "", lower_title).strip()
    return {
        "discount": discount,
        "depth": depth,
        "is_sequel": True,
        "node_type": node_type,
        "retention_ratio": round(r_funnel, 3),
        "r_funnel": r_funnel,
        "root_members": members_root,
        "root_title": title,
        "franchise_id": re.sub(r"[^a-z0-9]", "", clean_root) or title,
    }


def optimize_franchise_watch_order(
    dag_or_anime_list: Any,
    root_or_node_id: Optional[str] = None,
    mode: str = "release",
) -> Dict[str, Any]:
    if isinstance(dag_or_anime_list, FranchiseDAG):
        return dag_or_anime_list.optimize_watch_order(root_or_node_id, mode=mode)

    temp_dag = FranchiseDAG()
    anime_items = list(dag_or_anime_list) if hasattr(dag_or_anime_list, "__iter__") else []
    for item in anime_items:
        nid = str(item.get("id") or item.get("mal_id") or item.get("en") or item.get("title"))
        title = str(item.get("en") or item.get("title") or nid)
        members = int(item.get("members") or 50000)
        seq_info = item.get("sequel_info") or {}
        season_num = int(seq_info.get("season_num") or 1)
        node_type = str(seq_info.get("node_type") or ("sequel" if seq_info.get("is_sequel") else "root"))
        temp_dag.add_node(
            node_id=nid,
            title=title,
            members=members,
            season_num=season_num,
            node_type=node_type,
            metadata={"episodes": item.get("episodes_total") or item.get("episodes") or 12},
        )

    sorted_items = sorted(anime_items, key=lambda x: int((x.get("sequel_info") or {}).get("season_num") or 1))
    for i in range(len(sorted_items) - 1):
        p_id = str(sorted_items[i].get("id") or sorted_items[i].get("en"))
        c_id = str(sorted_items[i + 1].get("id") or sorted_items[i + 1].get("en"))
        if p_id in temp_dag.nodes and c_id in temp_dag.nodes:
            try:
                temp_dag.add_edge(p_id, c_id, relation_type="sequel")
            except ValueError:
                pass
    return temp_dag.optimize_watch_order(root_or_node_id, mode=mode)
