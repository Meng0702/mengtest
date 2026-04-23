import streamlit as st
import subprocess
import json
import tempfile
import os

# ===== 必填字段 =====
REQUIRED_FIELDS = [
    "Label",
    "ContentProducer",
    "ProduceID",
    "ContentPropagator",
    "PropagateID"
]

# ===== 渲染卡片 =====
def render_result_card(status, filename, reason):
    if status == "PASS":
        bg_color = "#e6f4ea"
        text_color = "#1e7e34"
        text = f"{filename} passed"
        reason_html = ""
    else:
        bg_color = "#fdecea"
        text_color = "#b02a37"
        text = f"{filename} failed"
        reason_html = f"<br><strong>Reason:</strong> {reason}"

    return f"""
    <div style="
        background-color: {bg_color};
        color: {text_color};
        padding: 12px 16px;
        border-radius: 10px;
        font-size: 14px;
        margin: 10px 0;
        border: 1px solid {text_color}20;
    ">
        <div style="font-weight:600;">
            {'✅' if status=='PASS' else '❌'} {text}
        </div>
        {reason_html}
    </div>
    """

# ===== 提取 AIGC JSON =====
def get_aigc_json(file_path):
    result = subprocess.run(
        ["exiftool", "-j", "-Aigc", file_path],
        capture_output=True,
        text=True
    )

    if result.returncode != 0 or not result.stdout:
        return None

    data = json.loads(result.stdout)[0]
    aigc_raw = data.get("Aigc")

    if not aigc_raw:
        return None

    try:
        return json.loads(aigc_raw)
    except:
        return None

# ===== 校验 AIGC =====
def validate_aigc(aigc_json):
    missing = []
    empty = []
    invalid = []

    for f in REQUIRED_FIELDS:
        if f not in aigc_json:
            missing.append(f)
        elif str(aigc_json[f]).strip() == "":
            empty.append(f)

    # Label 校验
    if aigc_json.get("Label") != "1":
        invalid.append("Label should be '1'")

    # ID 一致性
    mismatch = aigc_json.get("ProduceID") != aigc_json.get("PropagateID")

    valid = not missing and not empty and not mismatch and not invalid

    return {
        "valid": valid,
        "missing": missing,
        "empty": empty,
        "invalid": invalid,
        "mismatch": mismatch
    }

# ===== UI =====
st.title("🔍 AIGC Metadata Checker")

uploaded_files = st.file_uploader(
    "拖拽图片 / 视频文件到这里",
    accept_multiple_files=True
)

if uploaded_files:
    results = []

    for file in uploaded_files:
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(file.read())
            tmp_path = tmp.name

        # ===== 获取 AIGC =====
        aigc_json = get_aigc_json(tmp_path)

        # ===== 校验 =====
        if aigc_json:
            validation = validate_aigc(aigc_json)
        else:
            validation = {
                "valid": False,
                "missing": [],
                "empty": [],
                "invalid": ["No AIGC metadata found"],
                "mismatch": False
            }

        # ===== reason =====
        reason = " | ".join(
            validation["missing"] +
            validation["empty"] +
            validation.get("invalid", []) +
            (["ID mismatch"] if validation["mismatch"] else [])
        )

        result = {
            "file": file.name,
            "status": "PASS" if validation["valid"] else "FAIL",
            "missing": ", ".join(validation["missing"]),
            "empty": ", ".join(validation["empty"]),
            "invalid": ", ".join(validation.get("invalid", [])),
            "id_mismatch": validation["mismatch"],
            "aigc": aigc_json or {},
            "reason": reason
        }

        results.append(result)
        os.unlink(tmp_path)

    # ===== 展示 =====
    st.subheader("📊 检测结果")

    for r in results:
        st.markdown(
            render_result_card(r["status"], r["file"], r["reason"]),
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)

        with col1:
            if r["status"] == "FAIL":
                if "No AIGC metadata found" not in r["invalid"]:
                    if r["missing"]:
                        st.text(f"Missing: {r['missing']}")
                    if r["empty"]:
                        st.text(f"Empty: {r['empty']}")
                    if r["invalid"]:
                        st.text(f"Invalid: {r['invalid']}")

        with col2:
            if r["status"] == "FAIL":
                if r["id_mismatch"]:
                    st.text("ID mismatch")

                produce_id = r["aigc"].get("ProduceID")
                if produce_id:
                    st.text(f"ProduceID: {produce_id}")

        with st.expander("查看 AIGC JSON"):
            st.json(r["aigc"])

        st.divider()

    # ===== summary =====
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = len(results) - passed

    st.markdown(f"""
    ### 📈 Summary
    - ✅ PASS: {passed}
    - ❌ FAIL: {failed}
    """)

    # ===== 下载 =====
    json_str = json.dumps(results, indent=2, ensure_ascii=False)

    st.download_button(
        label="⬇️ 下载 JSON 报告",
        data=json_str,
        file_name="aigc_report.json",
        mime="application/json"
    )