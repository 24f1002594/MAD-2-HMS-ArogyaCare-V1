def get_email_template(title, content):
    return f"""
    <html>
    <head>
        <style>
            body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background-color: #eef2f7; margin: 0; padding: 30px 0; }}
            .wrapper {{ max-width: 580px; margin: auto; }}
            .top-bar {{ background: #0077b6; height: 6px; border-radius: 4px 4px 0 0; }}
            .card {{ background: #ffffff; border-radius: 0 0 8px 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); padding: 28px 32px; }}
            .title {{ font-size: 20px; font-weight: 700; color: #0077b6; margin: 0 0 20px 0; border-bottom: 1px solid #e9ecef; padding-bottom: 12px; }}
            .body {{ color: #444; line-height: 1.7; font-size: 15px; }}
            .sign-off {{ margin-top: 28px; color: #555; font-size: 14px; }}
            .footer {{ text-align: center; font-size: 11px; color: #aaa; margin-top: 16px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 13px; }}
            th, td {{ border: 1px solid #dee2e6; padding: 7px 10px; text-align: left; }}
            th {{ background: #f1f3f5; font-weight: 600; color: #555; }}
        </style>
    </head>
    <body>
        <div class="wrapper">
            <div class="top-bar"></div>
            <div class="card">
                <div class="title">{title}</div>
                <div class="body">
                    {content}
                    <div class="sign-off">Warm regards,<br><strong>Aarogya Care Team</strong></div>
                </div>
            </div>
            <div class="footer">&copy; Aarogya Care &mdash; Hospital Management System</div>
        </div>
    </body>
    </html>
    """
