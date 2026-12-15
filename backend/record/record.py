import os
from datetime import datetime, timezone
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from uuid import uuid4
from dotenv import load_dotenv 

load_dotenv()

def append_scan(
                *,
                scan_id: str,
                session_id: str,
                student_id: str | None,
                student_name: str | None,
                status: str,
                scanned_at: datetime,
            ) -> str:
    
    credentials = Credentials.from_service_account_file(
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )

    row = [
        scan_id,
        session_id,
        student_id or "",
        student_name or "",
        status,
        scanned_at.isoformat(timespec="seconds"),
    ]

    with build("sheets", "v4", credentials=credentials) as service:
        response = (
            service.spreadsheets()
            .values()
            .append(
                spreadsheetId=os.getenv("HADIR_SPREADSHEET_ID"),
                range="Scans!A:F",
                valueInputOption="RAW",
                insertDataOption="INSERT_ROWS",
                body={"values": [row]},
            )
            .execute()
        )

    return response["updates"]["updatedRange"]


if __name__ == "__main__":
    written_range = append_scan(
        scan_id=f"TEST-{uuid4().hex[:8]}",
        session_id="TEST-CLASS-01",
        student_id="0017",
        student_name="Test Student",
        status="present",
        scanned_at=datetime.now(timezone.utc),
    )
    print(f"Test row written to {written_range}")