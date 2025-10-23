from flask import Flask, request, send_file
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import datetime, csv, io, os, pickle

app = Flask(__name__)

# === Google Sheet 授权 ===
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
SPREADSHEET_ID = "1ywPdpvAin9O0u_JkTPZxBRT2cgr-_umg6aVqncndldc"  # 改成你自己的表
RANGE_NAME = "opens!A1:D"  # 表头：timestamp, uid, ip, user_agent


def get_creds():
    creds = None
    if os.path.exists('token.pkl'):
        with open('token.pkl', 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pkl', 'wb') as token:
            pickle.dump(creds, token)
    return creds


def append_to_sheet(values):
    """写入打开日志到 Google Sheet"""
    creds = get_creds()
    service = build('sheets', 'v4', credentials=creds)
    body = {'values': [values]}
    service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range=RANGE_NAME,
        valueInputOption='USER_ENTERED',
        insertDataOption='INSERT_ROWS',
        body=body
    ).execute()


@app.route("/open")
def open_tracker():
    """追踪像素接口"""
    uid = request.args.get("uid", "unknown")
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    ua = request.headers.get("User-Agent", "")
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 记录到 Google Sheet
    append_to_sheet([ts, uid, ip, ua])
    print(f"📩 Open recorded for UID: {uid}")

    # 返回1x1透明GIF
    gif_bytes = (
        b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00"
        b"\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
        b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02"
        b"D\x01\x00;"
    )
    return send_file(io.BytesIO(gif_bytes), mimetype="image/gif")


@app.route("/")
def home():
    return "✅ Tracker running. Use /open?uid=xxxx to log opens."


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
