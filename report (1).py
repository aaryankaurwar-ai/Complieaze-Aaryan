from calendar import monthrange
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from sqlalchemy import create_engine, text


DB_USER = "complieazeabc"
DB_PASSWORD = "postgresPass10"
DB_HOST = "10.96.13.4"
DB_PORT = "5432"
DB_NAME_COMBINED = "complieaze_textdb"
DB_NAME_USER = "user_textdb"
EXCLUDED_UPLOADERS = ["Pawan Patil", "Atharva Inamdar"]
EXCLUDED_USERS = ["PawanPatil", "AtharvaInamdar"]
EXCLUDED_REGULATORS = ["rbi", "sebi"]


def format_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").strftime("%d-%m-%Y")


def get_current_month_range():
    today = date.today()
    start_date = today.replace(day=1)
    end_date = today.replace(day=monthrange(today.year, today.month)[1])
    return start_date.isoformat(), end_date.isoformat()


def _build_engine(db_name, cfg=None, db_key=None):
    if cfg is not None and db_key is not None:
        db_cfg = cfg["RDBMS"][db_key]
        password_key = f"{db_key}_PASSWORD"
        password = quote_plus(str(cfg["RDBMS_PASSWORD"][password_key]))
        db_url = (
            f"{db_cfg['RDBMS_NAME']}://{db_cfg['USERNAME']}:{password}"
            f"@{db_cfg['HOST']}:{db_cfg['PORT']}/{db_cfg['DATABASE_NAME']}"
        )
        return create_engine(db_url)

    password = quote_plus(DB_PASSWORD)
    return create_engine(
        f"postgresql://{DB_USER}:{password}@{DB_HOST}:{DB_PORT}/{db_name}"
    )


def execute_query(engine, query, output_file, params=None):
    with engine.connect() as conn:
        df = pd.read_sql_query(text(query), conn, params=params or {})
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False)
        print(f"Data exported to {output_path}")
        return df


def _build_queries(start_date, end_date, output_dir):
    start_date_formatted = format_date(start_date)
    end_date_formatted = format_date(end_date)
    output_dir = Path(output_dir)

    return [
        (
            "monthly_upload_audit.csv",
            "combined",
            f"""
            SELECT regulator, meta->>'document_uploader' AS document_uploader, COUNT(*) AS count
            FROM docmeta
            WHERE regulator NOT IN ('rbi','sebi')
            AND meta->>'doc_type'='document'
            AND TO_TIMESTAMP(meta->>'checklist_timestamp','DD-MM-YYYY HH24:MI:SS')::DATE
            BETWEEN :start_date AND :end_date
            GROUP BY regulator, meta->>'document_uploader'
            ORDER BY count DESC
            """,
            {"start_date": start_date, "end_date": end_date},
            output_dir / "monthly_upload_audit.csv",
        ),
        (
            "monthly_user_checklist_audit.csv",
            "user",
            f"""
            SELECT ua.username, cu.lob, CASE WHEN ua.command='action' THEN 'checklist' END AS command_name,
                   CASE WHEN ua.command='action' THEN ua.regulator ELSE '' END AS regulator_name,
                   COUNT(*) AS count
            FROM user_audit as ua LEFT JOIN cfg_users as cu ON ua.username = cu.user_name
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND ua.username NOT LIKE 'AtharvaInamdar%'
            AND ua.command='action'
            AND ua.timestamp BETWEEN TO_TIMESTAMP(:start_date_formatted, 'DD-MM-YYYY')
            AND TO_TIMESTAMP(:end_date_formatted, 'DD-MM-YYYY')
            GROUP BY ua.username, cu.lob, ua.command, ua.regulator
            ORDER BY ua.username, count DESC
            """,
            {
                "start_date_formatted": start_date_formatted,
                "end_date_formatted": end_date_formatted,
            },
            output_dir / "monthly_user_checklist_audit.csv",
        ),
        (
            "monthly_user_rcm_generation.csv",
            "user",
            f"""
            SELECT ua.username, cu.lob, CASE WHEN ua.command='rcm' THEN 'rcm' END AS command_name,
                   CASE WHEN ua.command='rcm' THEN ua.regulator ELSE '' END AS regulator_name,
                   COUNT(*) AS count
            FROM user_audit as ua LEFT JOIN cfg_users as cu ON ua.username = cu.user_name
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND ua.username NOT LIKE 'AtharvaInamdar%'
            AND ua.command='rcm'
            AND ua.timestamp BETWEEN TO_TIMESTAMP(:start_date_formatted, 'DD-MM-YYYY')
            AND TO_TIMESTAMP(:end_date_formatted, 'DD-MM-YYYY')
            GROUP BY ua.username, cu.lob, ua.command, ua.regulator
            ORDER BY ua.username, count DESC
            """,
            {
                "start_date_formatted": start_date_formatted,
                "end_date_formatted": end_date_formatted,
            },
            output_dir / "monthly_user_rcm_generation.csv",
        ),
        (
            "monthly_user_audit.csv",
            "user",
            f"""
            SELECT ua.username, ua.command, cu.lob, COUNT(*) AS count
            FROM cfg_users as cu RIGHT JOIN user_audit as ua ON cu.user_name = ua.username
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND ua.username NOT LIKE 'AtharvaInamdar%'
            AND ua.timestamp BETWEEN TO_TIMESTAMP(:start_date_formatted, 'DD-MM-YYYY')
            AND TO_TIMESTAMP(:end_date_formatted, 'DD-MM-YYYY')
            GROUP BY ua.username, cu.lob, ua.command
            ORDER BY ua.username, count DESC
            """,
            {
                "start_date_formatted": start_date_formatted,
                "end_date_formatted": end_date_formatted,
            },
            output_dir / "monthly_user_audit.csv",
        ),
        (
            "monthly_user_invitation_audit.csv",
            "user",
            """
            SELECT user_name, lob, invitation_status
            FROM cfg_users
            WHERE creation_ts::date BETWEEN :start_date AND :end_date
            """,
            {"start_date": start_date, "end_date": end_date},
            output_dir / "monthly_user_invitation_audit.csv",
        ),
        (
            "cumulative_user_invitation_audit.csv",
            "user",
            "SELECT user_name, lob, invitation_status FROM cfg_users",
            {},
            output_dir / "cumulative_user_invitation_audit.csv",
        ),
        (
            "cumulative_user_audit.csv",
            "user",
            """
            SELECT ua.username, ua.command, cu.lob, COUNT(*) AS count
            FROM cfg_users as cu RIGHT JOIN user_audit as ua ON cu.user_name = ua.username
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND TRIM(LOWER(ua.username)) NOT LIKE 'atharvainamdar%'
            GROUP BY ua.username, cu.lob, ua.command
            ORDER BY ua.username, count DESC
            """,
            {},
            output_dir / "cumulative_user_audit.csv",
        ),
        (
            "cumulative_user_checklist_audit.csv",
            "user",
            """
            SELECT ua.username, cu.lob, CASE WHEN ua.command='action' THEN 'checklist' END AS command_name,
                   CASE WHEN ua.command='action' THEN ua.regulator ELSE '' END AS regulator_name,
                   COUNT(*) AS count
            FROM user_audit as ua LEFT JOIN cfg_users as cu ON ua.username = cu.user_name
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND TRIM(LOWER(ua.username)) NOT LIKE 'atharvainamdar%'
            AND ua.command='action'
            GROUP BY ua.username, cu.lob, ua.command, ua.regulator
            ORDER BY ua.username, count DESC
            """,
            {},
            output_dir / "cumulative_user_checklist_audit.csv",
        ),
        (
            "cumulative_user_rcm_generation.csv",
            "user",
            """
            SELECT ua.username, cu.lob, CASE WHEN ua.command='rcm' THEN 'rcm' END AS command_name,
                   CASE WHEN ua.command='rcm' THEN ua.regulator ELSE '' END AS regulator_name,
                   COUNT(*) AS count
            FROM user_audit as ua LEFT JOIN cfg_users as cu ON ua.username = cu.user_name
            WHERE ua.username NOT LIKE 'PawanPatil%'
            AND TRIM(LOWER(ua.username)) NOT LIKE 'atharvainamdar%'
            AND ua.command='rcm'
            GROUP BY ua.username, cu.lob, ua.command, ua.regulator
            ORDER BY ua.username, count DESC
            """,
            {},
            output_dir / "cumulative_user_rcm_generation.csv",
        ),
        (
            "cumulative_upload_audit.csv",
            "combined",
            """
            SELECT regulator, meta->>'document_uploader' AS document_uploader, COUNT(*) AS count
            FROM docmeta
            WHERE regulator NOT IN ('rbi','sebi')
            AND meta->>'doc_type'='document'
            AND meta->>'document_uploader' NOT LIKE 'Pawan Patil%'
            AND TRIM(LOWER(meta->>'document_uploader')) NOT LIKE 'atharva inamdar%'
            GROUP BY regulator, meta->>'document_uploader'
            ORDER BY count DESC
            """,
            {},
            output_dir / "cumulative_upload_audit.csv",
        ),
    ]


def generate_pipeline_report(cfg=None, start_date=None, end_date=None, output_dir="/tmp/complieaze_pipeline_reports"):
    if start_date is None or end_date is None:
        start_date, end_date = get_current_month_range()

    engine_combined = _build_engine(DB_NAME_COMBINED, cfg=cfg, db_key="TEXTDB")
    engine_user = _build_engine(DB_NAME_USER, cfg=cfg, db_key="USER")
    engine_mapping = {
        "combined": engine_combined,
        "user": engine_user,
    }

    report_frames = {}
    generated_files = []
    for report_name, engine_key, query, params, output_file in _build_queries(start_date, end_date, output_dir):
        report_frames[report_name] = execute_query(
            engine_mapping[engine_key],
            query,
            output_file,
            params=params,
        )
        generated_files.append(str(output_file))

    upload_df = report_frames["monthly_upload_audit.csv"]
    checklist_df = report_frames["monthly_user_checklist_audit.csv"]
    rcm_df = report_frames["monthly_user_rcm_generation.csv"]
    invitation_df = report_frames["monthly_user_invitation_audit.csv"]

    active_users = pd.concat(
        [
            checklist_df["username"] if not checklist_df.empty else pd.Series(dtype=str),
            rcm_df["username"] if not rcm_df.empty else pd.Series(dtype=str),
        ]
    ).dropna().nunique()

    summary_metrics = [
        ("Documents Uploaded This Month", int(upload_df["count"].sum()) if not upload_df.empty else 0),
        ("Unique Uploaders This Month", int(upload_df["document_uploader"].fillna("").replace("", pd.NA).dropna().nunique()) if not upload_df.empty else 0),
        ("Active Users This Month", int(active_users)),
        ("Checklist Runs This Month", int(checklist_df["count"].sum()) if not checklist_df.empty else 0),
        ("RCM Runs This Month", int(rcm_df["count"].sum()) if not rcm_df.empty else 0),
        ("User Invitations This Month", int(len(invitation_df))),
    ]

    return {
        "report_period": f"{datetime.strptime(start_date, '%Y-%m-%d').strftime('%d %b %Y')} to {datetime.strptime(end_date, '%Y-%m-%d').strftime('%d %b %Y')}",
        "summary_metrics": summary_metrics,
        "generated_files": generated_files,
    }


def main():
    report = generate_pipeline_report()
    print(f"Generated report files: {report['generated_files']}")
    print("All queries executed successfully.")


if __name__ == "__main__":
    main()
