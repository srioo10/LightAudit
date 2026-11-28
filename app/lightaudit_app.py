"""LightAudit on Streamlit. Run: streamlit run app/lightaudit_app.py"""
import json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import streamlit as st
import streamlit.components.v1 as components

BUNDLES = ROOT / "bundles"
SITE = "https://srioo10.github.io/LightAudit/viewer/index.html"  # the real web app, hosted on GitHub Pages
WORD = {"CONSISTENT": "Consistent", "SUSPICIOUS": "Suspicious", "INSUFFICIENT": "Insufficient evidence", "CONFLICT": "Conflict"}
MAX_MB = 15

st.set_page_config(page_title="LightAudit", layout="wide")
st.title("LightAudit")
st.caption("Checks whether every part of a photo was lit by the same light. Edits pasted from other photos usually weren't.")


def show_report(d: Path):
    m = json.loads((d / "manifest.json").read_text())
    f = m["fusion"]
    st.subheader(f"{WORD.get(f['verdict'], f['verdict'])}: {m['title']}")
    if f.get("text"):
        st.write(f["text"] if isinstance(f["text"], str) else " ".join(map(str, f["text"])))
    rep = d / "report.html"
    if rep.exists():
        components.html(rep.read_text(), height=1400, scrolling=True)  # our own generated report, never raw user HTML
    else:
        st.image(str(d / "image.png"))


demo, upload = st.tabs(["Demo cases", "Audit your photo"])

with demo:
    st.markdown(f"[Open full screen]({SITE})")
    components.iframe(SITE, height=900, scrolling=True)

with upload:
    st.info("This server has no GPU and no neural normal models, so uploads use rough image-gradient normals. "
            "Treat the verdict as a demo only: even an unedited photo can come back Conflict. "
            "Run locally with the models for real audits.")
    f = st.file_uploader("Photo (JPG or PNG)", type=["jpg", "jpeg", "png"])
    if f is not None:
        if f.size > MAX_MB * 1024 * 1024:  # trust boundary: refuse huge uploads before decoding
            st.error(f"File is over {MAX_MB} MB.")
        elif st.button("Run audit", type="primary"):
            from lightaudit.cli import audit_image
            with tempfile.TemporaryDirectory() as tmp, st.status("Auditing...") as s:
                img = Path(tmp) / ("upload" + Path(f.name).suffix.lower())
                img.write_bytes(f.getvalue())
                try:
                    d = audit_image(img, name="upload", title="Uploaded photo", regions="slic", normals="depth_anything",
                                    html=True, root=Path(tmp), progress=s.write)
                    s.update(label="Done", state="complete")
                    show_report(d)
                except Exception as e:  # show the failure instead of a blank page
                    s.update(label="Audit failed", state="error")
                    st.exception(e)
