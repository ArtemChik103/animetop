"""
Smart UI Dashboard Generator for AnimeTop.
Renders standalone HTML with Tailwind CSS, Smart Toolbar, Leaderboard Table,
Card density toggle, Bookmarks, 1v1 Compare Modal, and XML export.
"""

import os
import json
from typing import List, Dict, Any, Optional


class DashboardGenerator:
    """Compiles enriched anime datasets into a standalone interactive web dashboard."""

    DEFAULT_TEMPLATE_PATH = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "templates", "dashboard.html"
    )

    @classmethod
    def generate(
        cls,
        anime_data: List[Dict[str, Any]],
        output_path: str = "public/index.html",
        template_path: Optional[str] = None
    ) -> str:
        """
        Builds the standalone HTML file from anime data.
        
        Args:
            anime_data: List of enriched anime dictionaries.
            output_path: Target HTML file path.
            template_path: Optional path to custom HTML template.
            
        Returns:
            Resolved absolute path to the generated HTML file.
        """
        # Ensure strict monotonicity by CQI descending
        sorted_data = sorted(anime_data, key=lambda x: x.get("cqi", 0.0), reverse=True)
        for i, item in enumerate(sorted_data, 1):
            item["rank"] = i

        studios = sorted(
            list(
                set(
                    x["studio"]
                    for x in sorted_data
                    if x.get("studio") and x.get("studio") != "Unknown"
                )
            )
        )
        studio_options = "\n".join(
            f'            <option value="{st}">{st}</option>' for st in studios
        )
        anime_json_str = json.dumps(sorted_data, ensure_ascii=False)

        tpl_path = template_path or cls.DEFAULT_TEMPLATE_PATH
        if not os.path.exists(tpl_path):
            raise FileNotFoundError(f"Template not found at: {tpl_path}")

        with open(tpl_path, "r", encoding="utf-8") as f:
            template_content = f.read()

        html_ready = template_content.replace("__STUDIO_OPTIONS__", studio_options)
        html_ready = html_ready.replace("__ANIME_DATA_JSON__", anime_json_str)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_ready)

        return os.path.abspath(output_path)
