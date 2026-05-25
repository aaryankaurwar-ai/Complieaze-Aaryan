import smtplib
from email.message import EmailMessage
from html import escape


# ------------------------ Email Notifier ------------------------
class EmailNotifier:
    def __init__(self, sender_email, sender_password, receivers):
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.receivers = receivers

    def send(self, subject, html_body, attachment_stream, attachment_name):
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.sender_email
        msg["To"] = ", ".join(self.receivers)
        msg.set_content(html_body, subtype='html')
        msg.add_alternative(html_body, subtype='html')

        if attachment_stream:
            msg.add_attachment(
                attachment_stream.read(),
                maintype='application',
                subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                filename=attachment_name
            )

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(self.sender_email, self.sender_password)
            smtp.send_message(msg)

    def build_new_documents_html(self, document_names, summary_metrics=None, report_period=None):
        doc_items = "".join(
            f"<li>{escape(document_name)}</li>"
            for document_name in document_names
        )
        metrics_html = ""
        if summary_metrics:
            metric_rows = "".join(
                f"<tr><td>{escape(str(label))}</td><td>{escape(str(value))}</td></tr>"
                for label, value in summary_metrics
            )
            period_html = f"<p><b>Report generated at:</b> {escape(report_period)}</p>" if report_period else ""
            metrics_html = f"""
            <p><b>Important pipeline metrics</b></p>
            {period_html}
            <table style="border-collapse: collapse; width: 100%;">
                <thead>
                    <tr>
                        <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Metric</th>
                        <th style="border: 1px solid #ddd; padding: 8px; text-align: left;">Value</th>
                    </tr>
                </thead>
                <tbody>
                    {metric_rows}
                </tbody>
            </table>
            """
        return f"""
        <html>
        <body>
            <p><strong>Dear User,</strong></p>
            <p>The following new documents were ingested into the database:</p>
            <ul>
                {doc_items}
            </ul>
            {metrics_html}
            <p>Best Regards,<br><b>Complieaze Team</b></p>
        </body>
        </html>
        """

    def send_new_documents_notification(self, document_names, subject=None, summary_metrics=None, report_period=None):
        if not document_names:
            return

        if subject is None:
            subject = "Complieaze | Newly Ingested Documents"

        html_body = self.build_new_documents_html(
            document_names=document_names,
            summary_metrics=summary_metrics,
            report_period=report_period,
        )
        self.send(
            subject=subject,
            html_body=html_body,
            attachment_stream=None,
            attachment_name=None,
        )
