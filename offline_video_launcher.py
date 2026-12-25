"""Local foreground launcher. No automatic installation, restart or retry."""
import argparse
import json
import socket
from offline_generation_workflow import run_offline_generation

PORT=7867
ALLOWED={"/studio","/api/backend/verified-preview","/verified-preview/","/verified-preview/video"}

def port_available():
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1",PORT))
            return True
        except OSError:
            return False

def guard(application):
    from starlette.responses import Response
    async def wrapped(scope,receive,send):
        if scope["type"]=="websocket":
            return await send({"type":"websocket.close","code":1008})
        if scope["type"]=="http":
            client=scope.get("client")
            if not client or client[0]!="127.0.0.1":
                return await Response(status_code=403)(scope,receive,send)
            if scope["method"]!="GET":
                return await Response(status_code=405)(scope,receive,send)
            if scope["path"] not in ALLOWED:
                return await Response(status_code=403)(scope,receive,send)
        await application(scope,receive,send)
    return wrapped

def prepare_application(prompt,*,approved=False):
    result=dict(status="APPROVAL_REQUIRED",preview_ready=False,automatic_retry=False)
    if approved is not True:
        return result,None
    if not port_available():
        return dict(result,status="PREVIEW_PORT_OCCUPIED"),None
    try:
        from app import app,attach_verified_video_preview
        import uvicorn
    except ImportError:
        return dict(result,status="APPLICATION_DEPENDENCIES_MISSING"),None
    if getattr(app.state,"verified_video_preview_attached",False):
        return dict(result,status="PREVIEW_ALREADY_ATTACHED"),None
    try:
        execution=run_offline_generation(prompt,approved=True)
    except Exception:
        return dict(result,status="GENERATION_OUTCOME_UNKNOWN"),None
    if not isinstance(execution,dict):
        return dict(result,status="GENERATION_OUTCOME_UNKNOWN"),None
    if execution.get("status")=="VIDEO_OUTPUT_VERIFIED" and execution.get("verified") is not True:
        return dict(result,status="VIDEO_OUTPUT_REVIEW_REQUIRED",execution=execution),None
    if execution.get("status")!="VIDEO_OUTPUT_VERIFIED":
        return dict(result,status=execution.get("status","GENERATION_REVIEW_REQUIRED"),execution=execution),None
    try:
        attach_verified_video_preview(app,execution,approved=True)
        return dict(result,status="PREVIEW_PREPARED",execution=execution,
                    preview_url=f"http://127.0.0.1:{PORT}/verified-preview/"),guard(app)
    except Exception:
        return dict(result,status="PREVIEW_ATTACHMENT_REVIEW_REQUIRED",execution=execution),None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prompt",required=True)
    parser.add_argument("--approve-offline-generation",action="store_true")
    args=parser.parse_args()
    report,application=prepare_application(args.prompt,approved=args.approve_offline_generation)
    print(json.dumps(report),flush=True)
    if application is None:
        return 1
    if not port_available():
        print("PREVIEW_PORT_OCCUPIED",flush=True)
        return 1
    import uvicorn
    uvicorn.run(application,host="127.0.0.1",port=PORT,workers=1,proxy_headers=False)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
