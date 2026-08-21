"""
Report generation for automation runs.
Produces HTML and JSON reports with detailed statistics.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

from ..core.logger import logger
from ..core.checkpoint import CheckpointDB
from ..core.models import ProcessingStatus


class ReportGenerator:
    """Generate HTML and JSON reports for automation runs."""
    
    def __init__(self, output_dir: str = "./reports"):
        """
        Initialize report generator.
        
        Args:
            output_dir: Directory for report output
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Report generator initialized: {self.output_dir}")
    
    def generate_report(
        self,
        session_id: str,
        checkpoint_db: CheckpointDB,
        stats: Dict[str, int],
        duration_seconds: Optional[float] = None,
    ) -> Dict[str, Path]:
        """
        Generate HTML and JSON reports for a session.
        
        Args:
            session_id: Session identifier
            checkpoint_db: CheckpointDB instance
            stats: Session statistics
            duration_seconds: Total execution duration
            
        Returns:
            Dictionary with paths to generated report files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name = f"mda_setup_{timestamp}"
        
        # Get session data
        session_stats = checkpoint_db.get_session_stats(session_id)
        failed_mdas = checkpoint_db.get_failed_mdas(session_id)
        
        # Prepare report data
        report_data = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "duration_seconds": duration_seconds,
            "statistics": {
                "total": session_stats["total"],
                "completed": session_stats["completed"],
                "failed": session_stats["failed"],
                "pending": session_stats["pending"],
                "success_rate_percent": (
                    session_stats["completed"] / session_stats["total"] * 100
                    if session_stats["total"] > 0 else 0
                ),
            },
            "failed_mdas": failed_mdas,
        }
        
        # Generate reports
        html_path = self._generate_html_report(base_name, report_data)
        json_path = self._generate_json_report(base_name, report_data)
        
        logger.info(f"Reports generated: {html_path}, {json_path}")
        
        return {
            "html": html_path,
            "json": json_path,
        }
    
    def _generate_json_report(self, base_name: str, data: Dict[str, Any]) -> Path:
        """Generate JSON report."""
        json_path = self.output_dir / f"{base_name}.json"
        
        with open(json_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        logger.debug(f"JSON report saved: {json_path}")
        return json_path
    
    def _generate_html_report(self, base_name: str, data: Dict[str, Any]) -> Path:
        """Generate HTML report."""
        html_path = self.output_dir / f"{base_name}.html"
        
        stats = data["statistics"]
        failed_count = len(data["failed_mdas"])
        
        # Calculate status color
        success_rate = stats["success_rate_percent"]
        if success_rate >= 95:
            status_color = "#28a745"  # Green
            status_text = "Excellent"
        elif success_rate >= 80:
            status_color = "#ffc107"  # Yellow
            status_text = "Good"
        else:
            status_color = "#dc3545"  # Red
            status_text = "Needs Review"
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MDA Automation Report - {data['timestamp']}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: #f5f5f5;
            color: #333;
            line-height: 1.6;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 8px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            font-size: 28px;
            margin-bottom: 10px;
        }}
        .header p {{
            opacity: 0.9;
            margin-bottom: 5px;
        }}
        .status-badge {{
            display: inline-block;
            background: {status_color};
            color: white;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
            margin-top: 10px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-left: 4px solid #667eea;
        }}
        .stat-card.success {{
            border-left-color: #28a745;
        }}
        .stat-card.danger {{
            border-left-color: #dc3545;
        }}
        .stat-card.warning {{
            border-left-color: #ffc107;
        }}
        .stat-card h3 {{
            color: #666;
            font-size: 12px;
            text-transform: uppercase;
            margin-bottom: 8px;
        }}
        .stat-card .value {{
            font-size: 32px;
            font-weight: bold;
            color: #333;
        }}
        .section {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .section h2 {{
            font-size: 18px;
            margin-bottom: 15px;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        table th {{
            background: #f5f5f5;
            padding: 12px;
            text-align: left;
            font-weight: bold;
            border-bottom: 2px solid #ddd;
        }}
        table td {{
            padding: 12px;
            border-bottom: 1px solid #eee;
        }}
        table tr:hover {{
            background: #f9f9f9;
        }}
        .error-msg {{
            color: #dc3545;
            font-size: 13px;
            font-family: monospace;
        }}
        .progress-bar {{
            width: 100%;
            height: 8px;
            background: #e9ecef;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 10px;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #28a745, #20c997);
            width: {success_rate}%;
            transition: width 0.3s ease;
        }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>MDA Automation Report</h1>
            <p><strong>Session ID:</strong> {data['session_id']}</p>
            <p><strong>Generated:</strong> {data['timestamp']}</p>
            {f'<p><strong>Duration:</strong> {data["duration_seconds"]:.1f} seconds</p>' if data['duration_seconds'] else ''}
            <div class="status-badge">{status_text} - {success_rate:.1f}% Success Rate</div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total MDAs</h3>
                <div class="value">{stats['total']}</div>
            </div>
            <div class="stat-card success">
                <h3>Completed</h3>
                <div class="value">{stats['completed']}</div>
            </div>
            <div class="stat-card danger">
                <h3>Failed</h3>
                <div class="value">{stats['failed']}</div>
            </div>
            <div class="stat-card warning">
                <h3>Pending</h3>
                <div class="value">{stats['pending']}</div>
            </div>
        </div>

        <div class="section">
            <h2>Completion Progress</h2>
            <div class="progress-bar">
                <div class="progress-fill"></div>
            </div>
            <p style="margin-top: 10px; font-size: 13px;">
                {stats['completed']} of {stats['total']} MDAs completed successfully
            </p>
        </div>

        {self._generate_failed_mdas_table(data['failed_mdas']) if data['failed_mdas'] else ''}

        <div class="footer">
            <p>LASG MDA Automation Framework | Phase 2: SuperAdmin Setup</p>
            <p>Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
        """
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.debug(f"HTML report saved: {html_path}")
        return html_path
    
    @staticmethod
    def _generate_failed_mdas_table(failed_mdas: List[Dict[str, Any]]) -> str:
        """Generate HTML table for failed MDAs."""
        if not failed_mdas:
            return ""
        
        rows = "\n".join([
            f"""
            <tr>
                <td>{mda.get('mda_name', 'N/A')}</td>
                <td>{mda.get('mda_email', 'N/A')}</td>
                <td>{mda.get('attempt_count', 0)}</td>
                <td><span class="error-msg">{mda.get('error_message', 'Unknown error')}</span></td>
            </tr>
            """
            for mda in failed_mdas[:20]  # Show first 20
        ])
        
        more_text = f"... and {len(failed_mdas) - 20} more" if len(failed_mdas) > 20 else ""
        
        return f"""
        <div class="section">
            <h2>Failed MDAs ({len(failed_mdas)})</h2>
            <table>
                <thead>
                    <tr>
                        <th>MDA Name</th>
                        <th>Email</th>
                        <th>Attempts</th>
                        <th>Error</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
            {f'<p style="margin-top: 10px; color: #666; font-size: 12px;">{more_text}</p>' if more_text else ''}
        </div>
        """