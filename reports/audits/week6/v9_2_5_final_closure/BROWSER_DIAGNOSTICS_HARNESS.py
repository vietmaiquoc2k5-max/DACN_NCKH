import hashlib,json,os,sqlite3,subprocess,sys,time
from contextlib import closing
from pathlib import Path
import pytest
from playwright.sync_api import Browser,BrowserContext,Locator,LocatorAssertions

out=Path(os.environ["FW_FINAL_OUT"])
active={}
paths=["ground_truth_studio/dfire_page.py","ground_truth_studio/dfire_gallery.py","ground_truth_studio/dfire_review.py","ground_truth_studio/bbox_canvas/index.html","tests/test_dfire_v9_2_review.py"]
def hashes():
    return {p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
def event(kind, payload):
    if "folder" in active:
        with (active["folder"]/"timeline.jsonl").open("a",encoding="utf-8") as stream:
            stream.write(json.dumps({"time":time.time(),"kind":kind,"payload":payload},ensure_ascii=False)+"\n")
def revisions(tag):
    if "private" not in active: return
    db=active["private"]/"dfire_bbox_review.sqlite3"
    if not db.is_file(): return
    try:
        with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True,timeout=1)) as connection:
            rows=connection.execute("SELECT case_id,reviewer,revision,decision FROM decisions ORDER BY case_id,reviewer,revision").fetchall()
        event("sqlite_"+tag,rows)
    except sqlite3.Error as error:
        event("sqlite_"+tag+"_error",str(error))
def open_app(args,*a,**k):
    if isinstance(args,list) and "streamlit" in args and "ground_truth_studio/app.py" in args and "folder" in active:
        active["private"]=Path(k["env"]["GT_STUDIO_PRIVATE_DIR"])
        log=active["folder"]/f"streamlit-{time.time_ns()}.log"
        with log.open("wb") as stream:
            return previous_popen(args,*a,**{**k,"stdout":stream,"stderr":subprocess.STDOUT})
    return previous_popen(args,*a,**k)
def attach(p):
    if "folder" not in active or active.get("page") is p:
        return p
    active["page"]=p
    contexts=active.setdefault("traced_contexts",set())
    if p.context not in contexts:
        p.context.tracing.start(screenshots=True,snapshots=True)
        contexts.add(p.context)
    p.on("console",lambda msg:event("console", [msg.type,msg.text]))
    p.on("pageerror",lambda e:event("pageerror",str(e)))
    p.on("framenavigated",lambda frame:event("navigation",frame.url) if frame is p.main_frame else None)
    return p
def new_page(self,*a,**k):
    return attach(previous_page(self,*a,**k))
def context_page(self,*a,**k):
    return attach(previous_context_page(self,*a,**k))
def browser_exit(self,*a):
    if len(a)>1 and a[1] is not None:
        capture(a[1])
    revisions('before_browser_close')
    return previous_browser_exit(self,*a)
def capture(reason):
    if active.get("captured") or "page" not in active: return
    active["captured"]=True
    revisions("failure")
    page=active["page"]
    event("failure",{"error":str(reason),"url":page.url})
    dest=active["folder"]
    for attempt in (
        lambda:(dest/"dom.html").write_text(page.content(),encoding="utf-8"),
        lambda:(dest/"body.txt").write_text(page.locator("body").inner_text(timeout=2000),encoding="utf-8"),
        lambda:page.screenshot(path=dest/"screenshot.png",timeout=3500),
        lambda:page.context.tracing.stop(path=dest/"trace.zip"),
    ):
        try: attempt()
        except Exception as e: event("capture_error",str(e))
def wrapped(fn,observe=False):
    def invoke(self,*a,**k):
        name=str(getattr(self, "_impl_obj", self)) if fn is visible else str(self)
        watched=observe and any(term in name for term in ("Giữ bản nháp","Xác nhận và chuyển ảnh","Tôi đã kiểm tra ảnh và các box"))
        if watched:
            event("click_before",name)
            revisions("before_click")
        try:
            result=fn(self,*a,**k)
            if watched: event("click_dispatched",name)
            if fn is visible:
                locator=getattr(self._impl_obj,"_actual_locator",None)
                if locator is not None and "other.png" in str(locator):
                    revisions("after_other_visible")
            return result
        except Exception as e:
            capture(e)
            raise
    return invoke
class Hooks:
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self,item):
        active.clear()
        folder=out/f"run-{os.environ['FW_FINAL_RUN']}"/item.name
        folder.mkdir(parents=True,exist_ok=True)
        active["folder"]=folder
        outcome=yield
        if outcome.excinfo:
            capture(outcome.excinfo[1])
        revisions("test_end")
        active.clear()
previous_popen=subprocess.Popen
previous_page=Browser.new_page
previous_context_page=BrowserContext.new_page
previous_browser_exit=Browser.__exit__
visible=LocatorAssertions.to_be_visible
subprocess.Popen=open_app
Browser.new_page=new_page
BrowserContext.new_page=context_page
Browser.__exit__=browser_exit
Locator.click=wrapped(Locator.click,True)
LocatorAssertions.to_be_visible=wrapped(visible)
for name in ("to_be_checked","to_have_value","to_have_count","to_contain_text"):
    setattr(LocatorAssertions,name,wrapped(getattr(LocatorAssertions,name)))
start=hashes()
result=pytest.main(sys.argv[1:],plugins=[Hooks()])
run=os.environ["FW_FINAL_RUN"]
(out/f"run-{run}-receipt.json").write_text(json.dumps({"exit_code":int(result),"before":start,"after":hashes(),"args":sys.argv[1:]},indent=2),encoding="utf-8")
raise SystemExit(int(result))
