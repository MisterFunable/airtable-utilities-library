"""
PDF Report Generator for Airtable data.

Generates PDF reports from Airtable ticket data with
status summaries, participation metrics, and detailed tables.
"""

import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..core import Config, AirtableClient, setup_logging
from ..core.utils import sanitize_text

logger = setup_logging(__name__)

# Optional fpdf import - only required if generating PDFs
try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False
    FPDF = None


class PDFReportGenerator:
    """
    Generates PDF reports from Airtable ticket data.

    Creates formatted PDF reports with:
    - Sprint summary (date range, total tickets, points)
    - Status breakdown with points
    - Engineer participation metrics
    - Detailed ticket list

    Usage:
        generator = PDFReportGenerator(
            table_name="Tickets",
            project_name="PROJ"
        )
        generator.generate("output/report.pdf", days_back=14)
    """

    def __init__(
        self,
        table_name: str,
        project_name: str,
        engineer_table: Optional[str] = None,
        config: Optional[Config] = None
    ):
        """
        Initialize the PDF Report Generator.

        Args:
            table_name: Table containing ticket data
            project_name: Project name/key for filtering
            engineer_table: Optional table with engineer data
            config: Optional Config instance
        """
        if not FPDF_AVAILABLE:
            raise ImportError(
                "fpdf is required for PDF generation. "
                "Install it with: pip install fpdf2"
            )

        self.config = config or Config.for_airtable_only()
        self.table_name = table_name
        self.project_name = project_name
        self.engineer_table = engineer_table

        self.airtable = AirtableClient(
            self.config.airtable_api_key,
            self.config.airtable_base_id
        )

    def fetch_tickets(self, days_back: int = 14) -> List[Dict]:
        """
        Fetch tickets updated within the specified time range.

        Args:
            days_back: Number of days to look back

        Returns:
            List of ticket records
        """
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_back))
        cutoff_str = cutoff_date.strftime('%Y-%m-%d')

        formula = f"""
        AND(
            REGEX_MATCH({{Key}}, '^{self.project_name}-'),
            IS_AFTER({{Updated}}, '{cutoff_str}')
        )
        """

        records = self.airtable.get_all_records(self.table_name, formula=formula)
        logger.info(f"Fetched {len(records)} tickets from last {days_back} days")
        return records

    def fetch_engineers(self) -> Dict[str, str]:
        """
        Fetch engineer ID to name mapping.

        Returns:
            Dictionary mapping record ID to engineer name
        """
        if not self.engineer_table:
            return {}

        records = self.airtable.get_all_records(self.engineer_table)
        return {
            r['id']: r['fields'].get('Engineer', 'Unknown')
            for r in records
        }

    def build_status_summary(
        self,
        tickets: List[Dict]
    ) -> tuple:
        """
        Build status counts and points summary.

        Returns:
            Tuple of (status_counts, points_per_status, total_tickets)
        """
        status_counts = Counter()
        points_per_status = Counter()
        total_tickets = 0

        for record in tickets:
            fields = record.get('fields', {})
            status = fields.get('Status', 'Unknown')
            points = fields.get('Points', 0)

            if not isinstance(points, (int, float)):
                points = 0

            status_counts[status] += 1
            points_per_status[status] += points
            total_tickets += 1

        return dict(status_counts), dict(points_per_status), total_tickets

    def build_participation_summary(
        self,
        tickets: List[Dict],
        engineer_map: Dict[str, str]
    ) -> Dict[str, Dict]:
        """
        Build engineer participation summary.

        Returns:
            Dictionary mapping engineer name to their stats
        """
        user_summary = {}
        total_tickets = len(tickets)

        for record in tickets:
            fields = record.get('fields', {})
            status = fields.get('Status', 'Unknown')
            engineers = fields.get('Engineer', [])

            if not isinstance(engineers, list):
                engineers = [engineers] if engineers else []

            for eid in engineers:
                name = engineer_map.get(eid, str(eid))
                if name not in user_summary:
                    user_summary[name] = {'count': 0, 'statuses': Counter()}
                user_summary[name]['count'] += 1
                user_summary[name]['statuses'][status] += 1

        # Calculate participation percentages
        for engineer, data in user_summary.items():
            data['percentage'] = (data['count'] / total_tickets * 100) if total_tickets > 0 else 0

        return user_summary

    def generate(
        self,
        output_path: str,
        days_back: int = 14,
        logo_path: Optional[str] = None
    ) -> str:
        """
        Generate the PDF report.

        Args:
            output_path: Path for the output PDF
            days_back: Number of days to include
            logo_path: Optional path to logo image

        Returns:
            Path to the generated PDF
        """
        logger.info(f"Generating PDF report for {self.project_name}")

        # Fetch data
        tickets = self.fetch_tickets(days_back)
        engineer_map = self.fetch_engineers()

        if not tickets:
            logger.warning("No tickets found for the specified period")

        # Build summaries
        status_counts, points_per_status, total_tickets = self.build_status_summary(tickets)
        participation = self.build_participation_summary(tickets, engineer_map)

        # Create PDF
        pdf = self._create_pdf(logo_path)

        # Add content
        self._add_summary_page(
            pdf, days_back, total_tickets,
            sum(points_per_status.values()),
            status_counts, points_per_status,
            participation
        )

        self._add_ticket_table(pdf, tickets)

        # Save
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pdf.output(str(path))

        logger.info(f"PDF report saved to {path}")
        return str(path)

    def _create_pdf(self, logo_path: Optional[str] = None) -> Any:
        """Create and configure PDF instance."""
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=20)
        pdf.add_page()

        # Try to add header with logo
        if logo_path and os.path.exists(logo_path):
            pdf.image(logo_path, 15, 10, 28)

        pdf.set_font('Helvetica', 'B', 16)
        pdf.cell(0, 20, f'Ticket Report: {self.project_name}', ln=True, align='C')

        return pdf

    def _add_summary_page(
        self,
        pdf: Any,
        days_back: int,
        total_tickets: int,
        total_points: float,
        status_counts: Dict,
        points_per_status: Dict,
        participation: Dict
    ) -> None:
        """Add summary section to PDF."""
        now = datetime.now()
        start_date = now - timedelta(days=days_back)
        date_range = f"{start_date.strftime('%Y-%m-%d')} to {now.strftime('%Y-%m-%d')}"

        # Summary header
        pdf.set_font('Helvetica', 'B', 12)
        pdf.cell(0, 10, 'Summary', ln=True)
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(0, 6, f"Period: {date_range}", ln=True)
        pdf.cell(0, 6, f"Total Tickets: {total_tickets}", ln=True)
        pdf.cell(0, 6, f"Total Points: {total_points}", ln=True)
        pdf.ln(5)

        # Status breakdown
        pdf.set_font('Helvetica', 'B', 12)
        pdf.cell(0, 10, 'Status Breakdown', ln=True)
        pdf.set_font('Helvetica', '', 10)

        for status, count in sorted(status_counts.items()):
            points = points_per_status.get(status, 0)
            pdf.cell(0, 6, f"  {status}: {count} tickets, {points} points", ln=True)

        pdf.ln(5)

        # Participation
        if participation:
            pdf.set_font('Helvetica', 'B', 12)
            pdf.cell(0, 10, 'Engineer Participation', ln=True)
            pdf.set_font('Helvetica', '', 10)

            sorted_participation = sorted(
                participation.items(),
                key=lambda x: x[1]['percentage'],
                reverse=True
            )

            for engineer, data in sorted_participation:
                pdf.cell(
                    0, 6,
                    f"  {engineer}: {data['count']} tickets ({data['percentage']:.1f}%)",
                    ln=True
                )

    def _add_ticket_table(self, pdf: Any, tickets: List[Dict]) -> None:
        """Add ticket details table to PDF."""
        pdf.add_page()
        pdf.set_font('Helvetica', 'B', 12)
        pdf.cell(0, 10, 'Ticket Details', ln=True)

        # Table header
        pdf.set_font('Helvetica', 'B', 9)
        pdf.cell(30, 8, 'Key', border=1)
        pdf.cell(25, 8, 'Status', border=1)
        pdf.cell(0, 8, 'Summary', border=1, ln=True)

        # Table rows
        pdf.set_font('Helvetica', '', 9)
        sorted_tickets = sorted(
            tickets,
            key=lambda t: t['fields'].get('Updated', ''),
            reverse=True
        )

        for record in sorted_tickets:
            fields = record.get('fields', {})
            key = fields.get('Key', '')
            status = fields.get('Status', '')
            summary = sanitize_text(fields.get('Summary', ''))

            # Truncate long summaries
            if len(summary) > 70:
                summary = summary[:67] + "..."

            pdf.cell(30, 7, key, border=1)
            pdf.cell(25, 7, status[:15], border=1)
            pdf.cell(0, 7, summary, border=1, ln=True)
