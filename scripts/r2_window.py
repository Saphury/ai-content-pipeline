"""Interactive desktop launcher for the dedicated synthetic R2 check."""
import queue
import re
import threading

from botocore import exceptions as errors
from botocore.parsers import ResponseParserError
from scripts import verify_r2 as checks


def validate(account, access, secret):
    if not re.fullmatch("[0-9a-f]{32}", account):
        return "Account ID must be the 32-character ID from R2 Overview."
    if not re.fullmatch("[a-fA-F0-9]{32}", access):
        return "Use the 32-character S3 Access Key ID."
    if not re.fullmatch("[a-fA-F0-9]{64}", secret):
        return "Use the 64-character S3 Secret Access Key instead of the API token value."


def run(account, access, secret, report):
    stage = "Bucket access"

    def progress(message, **kwargs):
        nonlocal stage
        if "removed and absence" not in message:
            stage = message
        report(message)

    endpoint = f"https://{account}.r2.cloudflarestorage.com"
    try:
        store = checks.R2Store.configured(endpoint, checks.BUCKET, access, secret)
        result = store.client.list_objects_v2(Bucket=checks.BUCKET, MaxKeys=1)
        if result.get("KeyCount") != 0 or result.get("Contents"):
            return False, "Test bucket is not empty. No writes attempted. Leave existing files intact."
        checks.verify(store, endpoint, progress)
        stage = "Media checks"
        checks.verify_media(store, endpoint, progress)
    except Exception as exc:
        error = exc.__cause__ if isinstance(exc, checks.StorageError) else exc
        detail = "Check network access and the test bucket before retrying."
        for kind, reason in (
            (errors.SSLError, "TLS verification failed. Check the desktop trust store."),
            (errors.ProxyConnectionError, "Desktop proxy connection failed."),
            (errors.ConnectTimeoutError, "Connection timed out before R2 responded."),
            (errors.ReadTimeoutError, "Timed out waiting for R2. Result uncertain."),
            (errors.EndpointConnectionError, "Cannot reach the R2 endpoint. Check network and Account ID."),
            (errors.ConnectionClosedError, "Connection closed before a complete response."),
            (ResponseParserError, "Unexpected response format from the endpoint or proxy."),
            (checks.CheckFailed, "A validation check failed. Inspect the last completed step."),
        ):
            if isinstance(error, kind):
                detail = reason
                break
        if isinstance(error, errors.ClientError):
            code = error.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if type(code) is int:
                detail = f"HTTP {code}. " + {
                    503: "Service or network gateway unavailable.",
                    403: "Check the S3 keys and bucket permissions.",
                    404: "Check the account and bucket name.",
                }.get(code, detail)
        return False, f"Stopped during {stage} - {detail}"
    return True, "Passed. Revoke the temporary R2 token."


def main():
    import tkinter as tk
    from tkinter import ttk
    checks.use_system_trust()
    root = tk.Tk()
    root.title("Private R2 validation - v2")
    panel = ttk.Frame(root, padding=18)
    panel.pack()
    ttk.Label(panel, text=checks.BUCKET + " only · Synthetic files").pack()
    fields = []
    for label in ("Account ID", "Access Key ID", "Secret Access Key"):
        ttk.Label(panel, text=label).pack(anchor="w", pady=4)
        entry = ttk.Entry(panel, width=52, show="*", exportselection=False)
        entry.pack()
        fields.append(entry)
    status = ttk.Label(panel, text="v2 - Paste each value with Ctrl+V. Allow six minutes.", wraplength=430)
    status.pack(pady=10)
    events = queue.Queue()

    def start():
        values = tuple(field.get().strip() for field in fields)
        issue = validate(*values)
        if issue:
            status.config(text=issue)
            return
        button.config(state="disabled")
        for field in fields:
            field.config(state="disabled")
        status.config(text="Checking bucket access...")

        def worker():
            events.put(run(*values, lambda message: events.put((None, message))))

        threading.Thread(target=worker, daemon=False).start()

    def poll():
        while not events.empty():
            done, message = events.get()
            status.config(text=message)
            if done is not None:
                for field in fields:
                    field.config(state="normal")
                    if done:
                        field.delete(0, "end")
                button.config(state="disabled" if done else "normal",
                              text="Passed" if done else "Retry R2 test")
                print(message, flush=True)
        root.after(200, poll)

    button = ttk.Button(panel, text="Run R2 test", command=start)
    button.pack()
    fields[0].focus_set()
    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
