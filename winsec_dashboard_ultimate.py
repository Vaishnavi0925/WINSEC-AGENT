"""
WinSec-Agent Ultimate Dashboard v2.1
- Keys match scan.ps1 exactly
- All 15 checks always displayed
- Full Enable/Disable for every supported feature
- Robust JSON loading (handles BOM, non-zero exit codes)
"""

import streamlit as st
import json
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path
import subprocess
import os
import sys
import html as _html
import threading
import time
import re
import hashlib

st.set_page_config(page_title="WinSec-Agent", page_icon="🛡️",
                   layout="wide", initial_sidebar_state="expanded")

# ─── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Orbitron:wght@400;700&family=Rajdhani:wght@400;600&display=swap');

.stApp {
    background: linear-gradient(160deg,#05050f 0%,#090c16 60%,#050a0f 100%);
    font-family:'Rajdhani',sans-serif;
}

/* Remove white header bar completely */
[data-testid="stHeader"],
[data-testid="stToolbar"],
header[data-testid="stHeader"] {
    background: transparent !important;
    background-color: transparent !important;
    border-bottom: none !important;
    visibility: visible !important;
}

/* Keep sidebar toggle icon visible on dark themes */
[data-testid="collapsedControl"] {
    background: rgba(0, 255, 255, 0.12) !important;
    border: 1px solid rgba(0, 255, 255, 0.7) !important;
    border-radius: 8px !important;
    box-shadow: 0 0 10px rgba(0, 255, 255, 0.45) !important;
}
[data-testid="collapsedControl"]:hover {
    background: rgba(0, 255, 255, 0.22) !important;
}
[data-testid="collapsedControl"] svg,
[data-testid="collapsedControl"] * {
    color: #00ffff !important;
    fill: #00ffff !important;
    stroke: #00ffff !important;
    opacity: 1 !important;
}

/* Expanded sidebar collapse button visibility */
button[kind="header"] {
    color: #00ffff !important;
}
button[kind="header"] svg {
    fill: #00ffff !important;
    stroke: #00ffff !important;
}

/* Remove top padding that Streamlit adds to compensate for the header */
[data-testid="stAppViewContainer"] > .main,
.main .block-container {
    padding-top: 1rem !important;
}

/* Make main area background fully dark — no white flash */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(160deg,#05050f 0%,#090c16 60%,#050a0f 100%) !important;
}
.main {
    background: transparent !important;
}

/* Remove Deploy button area */
[data-testid="stDecoration"] {
    display: none !important;
}
#MainMenu { visibility: hidden !important; }
footer    { visibility: hidden !important; }
.stApp::after {
    content:""; position:fixed; top:0; left:0; width:100%; height:100%;
    background-image:
        linear-gradient(rgba(0,255,255,0.016) 1px,transparent 1px),
        linear-gradient(90deg,rgba(0,255,255,0.016) 1px,transparent 1px);
    background-size:46px 46px; pointer-events:none; z-index:0;
    animation:gmove 28s linear infinite;
}
@keyframes gmove{0%{transform:translateY(0)}100%{transform:translateY(46px)}}
@keyframes pglow{0%,100%{opacity:1}50%{opacity:.5}}

h1,h2,h3{
    font-family:'Orbitron',monospace !important; color:#00ffff !important;
    text-shadow:0 0 10px rgba(0,255,255,.8),0 0 24px rgba(0,255,255,.3);
    letter-spacing:3px;
}
p,li{ color:#c0d8e8; }

/* Sidebar */
[data-testid="stSidebar"]{
    background:linear-gradient(180deg,rgba(3,3,16,.99) 0%,rgba(7,7,22,.99) 100%) !important;
    border-right:1px solid rgba(0,255,255,.18) !important;
}
[data-testid="stSidebar"] *{ color:#00ffcc !important; }

/* Metric labels */
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p,
[data-testid="stMetricLabel"] div{
    color:#00ffcc !important; font-family:'Share Tech Mono',monospace !important;
    font-size:.7rem !important; letter-spacing:2px !important; opacity:1 !important;
}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] div{
    color:#00ffff !important; font-family:'Share Tech Mono',monospace !important;
    text-shadow:0 0 7px rgba(0,255,255,.55) !important;
}

/* Navigation dropdown */
[data-testid="stSidebar"] [data-baseweb="select"] div,
[data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-baseweb="select"] input{
    color:#00ffff !important; background:rgba(0,255,255,.05) !important;
    font-family:'Share Tech Mono',monospace !important;
}
[data-baseweb="menu"] li,[data-baseweb="menu"] [role="option"]{
    color:#00ffff !important; background:#090c16 !important;
    font-family:'Share Tech Mono',monospace !important;
}
[data-baseweb="menu"] li:hover{ background:rgba(0,255,255,.14) !important; }

/* Buttons */
.stButton>button{
    background:linear-gradient(135deg,rgba(0,255,255,.07),rgba(0,80,255,.07)) !important;
    color:#00ffff !important; border:1px solid rgba(0,255,255,.4) !important;
    border-radius:7px !important; font-family:'Share Tech Mono',monospace !important;
    letter-spacing:2px !important; font-size:.78rem !important; transition:all .2s !important;
}
.stButton>button:hover{
    background:rgba(0,255,255,.17) !important;
    box-shadow:0 0 13px rgba(0,255,255,.38) !important; transform:scale(1.03) !important;
}

/* Enable / Disable button variants */
.btn-en .stButton>button{
    background:rgba(0,180,70,.1) !important; color:#00ff88 !important;
    border:1px solid #00ff88 !important;
}
.btn-en .stButton>button:hover{ background:rgba(0,180,70,.22) !important; }
.btn-dis .stButton>button{
    background:rgba(220,50,50,.1) !important; color:#ff5555 !important;
    border:1px solid #ff5555 !important;
}
.btn-dis .stButton>button:hover{ background:rgba(220,50,50,.22) !important; }

/* Progress bar */
.stProgress>div>div>div>div{
    background:linear-gradient(90deg,#00ffff,#00ff88) !important;
    box-shadow:0 0 7px rgba(0,255,255,.45) !important;
}

/* Section header */
.shdr{
    font-family:'Share Tech Mono',monospace; color:#00ffff;
    border-bottom:1px solid rgba(0,255,255,.18);
    padding-bottom:.38rem; margin:1.3rem 0 .85rem 0;
    letter-spacing:3px; font-size:.82rem; text-transform:uppercase;
}

/* Metric card */
.mcard{
    background:rgba(0,255,255,.03); border:1px solid rgba(0,255,255,.2);
    border-radius:11px; padding:1.1rem;
    box-shadow:0 0 16px rgba(0,255,255,.07),inset 0 0 10px rgba(0,255,255,.025);
    transition:all .3s;
}
.mcard:hover{ border-color:rgba(0,255,255,.42); transform:translateY(-2px); }
.mlabel{ font-family:'Share Tech Mono',monospace; color:rgba(0,255,255,.55);
         font-size:.68rem; letter-spacing:3px; text-transform:uppercase; margin-bottom:.38rem; }
.mval  { font-family:'Share Tech Mono',monospace; font-size:2.1rem; font-weight:700; margin:0; line-height:1; }
.msub  { font-size:.76rem; margin-top:.32rem; opacity:.68; letter-spacing:1px; }

/* Check rows */
.crow{
    display:flex; align-items:center; justify-content:space-between;
    padding:.6rem .95rem; margin:.22rem 0;
    background:rgba(0,255,255,.022); border:1px solid rgba(0,255,255,.09);
    border-radius:8px; transition:background .2s;
}
.crow:hover{ background:rgba(0,255,255,.055); }
.cname{ font-family:'Share Tech Mono',monospace; color:#00ffee; font-size:.86rem; letter-spacing:1px; }
.crec { color:rgba(185,215,250,.68); font-size:.76rem; margin-top:.15rem; }

/* Badges */
.sb{
    display:inline-block; padding:.26rem .7rem; border-radius:16px;
    font-family:'Share Tech Mono',monospace; font-size:.68rem;
    font-weight:bold; letter-spacing:2px; text-transform:uppercase; white-space:nowrap;
}
.bok  { background:rgba(0,220,0,.09);   color:#00ff88; border:1px solid #00ff88; box-shadow:0 0 6px rgba(0,255,136,.28); }
.bwarn{ background:rgba(255,160,0,.09); color:#ffaa00; border:1px solid #ffaa00; box-shadow:0 0 6px rgba(255,170,0,.28); }
.bcrit{ background:rgba(240,30,30,.09); color:#ff4444; border:1px solid #ff4444; box-shadow:0 0 6px rgba(255,60,60,.28); animation:pglow 2s infinite; }
.binfo{ background:rgba(0,110,255,.09); color:#4499ff; border:1px solid #4499ff; }
.bunk { background:rgba(120,120,120,.09);color:#999999; border:1px solid #555555; }

/* Control center rows */
.frow{
    background:rgba(0,255,255,.022); border:1px solid rgba(0,255,255,.1);
    border-radius:9px; padding:.8rem 1rem; margin-bottom:.42rem;
}
.flabel{ font-family:'Share Tech Mono',monospace; color:#00ffff; font-size:.92rem;
         font-weight:700; text-shadow:0 0 5px rgba(0,255,255,.45); letter-spacing:1px; }
.fdesc { color:rgba(175,215,250,.65); font-size:.78rem; margin-top:.18rem; }
.fna   { color:rgba(0,255,255,.25); font-family:'Share Tech Mono',monospace;
         font-size:.7rem; padding:.5rem .1rem; }

/* Footer */
.footer{
    text-align:center; padding:1.4rem; margin-top:2.2rem;
    border-top:1px solid rgba(0,255,255,.13);
    font-family:'Share Tech Mono',monospace; color:rgba(0,255,255,.3);
    font-size:.7rem; letter-spacing:2px;
}
.stAlert{ backdrop-filter:blur(5px); }
[data-testid="stCaptionContainer"] p,small{ color:rgba(165,205,235,.72) !important; }
</style>
""", unsafe_allow_html=True)

# ─── ANIMATIONS & VISUAL ENHANCEMENTS (purely additive — no logic changes) ────
st.markdown("""
<style>
/* ── Particle canvas overlay ── */
#particle-canvas {
    position:fixed; top:0; left:0; width:100%; height:100%;
    pointer-events:none; z-index:1; opacity:.55;
}

/* ── Neon scan-line sweep — only active during scan (.scanning on body) ── */
body.scanning .stApp::before {
    content:"";
    position:fixed; top:-2px; left:0;
    width:100%; height:3px;
    background:linear-gradient(90deg,transparent,rgba(0,255,255,.85),rgba(0,255,136,.5),transparent);
    animation:scanline 2.2s linear infinite;
    pointer-events:none; z-index:9999;
    box-shadow:0 0 12px rgba(0,255,255,.7),0 0 24px rgba(0,255,255,.3);
}
.stApp::before { content:none; }
@keyframes scanline{
    0%  { top:-3px;  opacity:1; }
    85% { opacity:1; }
    100%{ top:100vh; opacity:0; }
}

/* ── Flicker-in for headings ── */
h1,h2,h3 {
    animation: flicker-in 1.1s ease forwards;
}
@keyframes flicker-in {
    0%  { opacity:0; text-shadow:none; }
    30% { opacity:.3; }
    50% { opacity:.9; text-shadow:0 0 18px rgba(0,255,255,.9); }
    60% { opacity:.5; }
    75% { opacity:1;  text-shadow:0 0 10px rgba(0,255,255,.8),0 0 24px rgba(0,255,255,.3); }
    85% { opacity:.8; }
    100%{ opacity:1;  text-shadow:0 0 10px rgba(0,255,255,.8),0 0 24px rgba(0,255,255,.3); }
}

/* ── Slide-fade-in for metric cards ── */
.mcard {
    animation: slide-up .55s cubic-bezier(.22,1,.36,1) both;
}
@keyframes slide-up {
    from { opacity:0; transform:translateY(22px); }
    to   { opacity:1; transform:translateY(0); }
}

/* ── Stagger delays for 4 metric cards ── */
.mcard:nth-child(1){ animation-delay:.05s; }
.mcard:nth-child(2){ animation-delay:.15s; }
.mcard:nth-child(3){ animation-delay:.25s; }
.mcard:nth-child(4){ animation-delay:.35s; }

/* ── Animated glowing border on mcard hover ── */
.mcard:hover {
    border-color:rgba(0,255,255,.55) !important;
    box-shadow:0 0 28px rgba(0,255,255,.18),inset 0 0 18px rgba(0,255,255,.06) !important;
    transform:translateY(-4px) !important;
}

/* ── Check rows: fade-slide in ── */
.crow {
    animation: row-fade .4s ease both;
    border-left: 3px solid rgba(0,255,255,.12);
    transition: border-left-color .25s, background .2s, transform .2s !important;
}
.crow:hover {
    border-left-color: rgba(0,255,255,.6) !important;
    transform: translateX(4px) !important;
    background: rgba(0,255,255,.06) !important;
}
@keyframes row-fade {
    from{ opacity:0; transform:translateX(-14px); }
    to  { opacity:1; transform:translateX(0); }
}

/* ── Control-center frow: animated entry ── */
.frow {
    animation: frow-in .45s ease both;
    border-left: 3px solid rgba(0,255,255,.1);
    transition: border-left-color .25s, box-shadow .25s, transform .2s;
}
.frow:hover {
    border-left-color: rgba(0,255,255,.5) !important;
    box-shadow: 0 0 20px rgba(0,255,255,.12) !important;
    transform: translateX(3px);
}
@keyframes frow-in {
    from{ opacity:0; transform:translateY(12px); }
    to  { opacity:1; transform:translateY(0); }
}

/* ── Section header: clean fade-in (no typing cursor) ── */
.shdr {
    animation: shdr-fadein .5s ease both;
}
@keyframes shdr-fadein {
    from{ opacity:0; transform:translateX(-8px); }
    to  { opacity:1; transform:translateX(0); }
}

/* ── Buttons: pulse glow on hover ── */
.stButton>button {
    position:relative;
    overflow:hidden;
    transition: all .22s ease !important;
}
.stButton>button::after {
    content:"";
    position:absolute; top:50%; left:50%;
    width:0; height:0;
    background:rgba(0,255,255,.15);
    border-radius:50%;
    transform:translate(-50%,-50%);
    transition: width .45s ease, height .45s ease, opacity .45s ease;
    opacity:0;
}
.stButton>button:hover::after {
    width:200%; height:200%;
    opacity:1;
}
.btn-en .stButton>button:hover {
    box-shadow: 0 0 18px rgba(0,255,136,.45) !important;
    transform: scale(1.05) !important;
}
.btn-dis .stButton>button:hover {
    box-shadow: 0 0 18px rgba(255,60,60,.4) !important;
    transform: scale(1.05) !important;
}

/* ── Security badge pulse for CRITICAL ── */
.bcrit {
    animation: pglow 1.6s infinite, badge-scale 1.6s ease-in-out infinite !important;
}
@keyframes badge-scale {
    0%,100%{ transform:scale(1);   }
    50%    { transform:scale(1.07); }
}

/* ── OK badge soft glow breathe ── */
.bok {
    animation: bok-breathe 3.5s ease-in-out infinite;
}
@keyframes bok-breathe {
    0%,100%{ box-shadow:0 0 6px rgba(0,255,136,.28); }
    50%    { box-shadow:0 0 14px rgba(0,255,136,.55); }
}

/* ── Sidebar logo pulse ── */
[data-testid="stSidebar"] [style*="Orbitron"] {
    animation: logo-pulse 4s ease-in-out infinite;
}
@keyframes logo-pulse {
    0%,100%{ text-shadow:0 0 14px rgba(0,255,255,.9); }
    50%    { text-shadow:0 0 28px rgba(0,255,255,1),0 0 50px rgba(0,255,255,.4); }
}

/* ── Animated border for expanders (LAN Network hosts) ── */
[data-testid="stExpander"] {
    border: 1px solid rgba(0,255,255,.15) !important;
    border-radius: 10px !important;
    transition: border-color .3s, box-shadow .3s !important;
    animation: expander-in .5s ease both;
}
[data-testid="stExpander"]:hover {
    border-color: rgba(0,255,255,.4) !important;
    box-shadow: 0 0 18px rgba(0,255,255,.1) !important;
}
@keyframes expander-in {
    from{ opacity:0; transform:translateY(8px); }
    to  { opacity:1; transform:translateY(0); }
}

/* ── Progress bar shimmer ── */
.stProgress>div>div>div>div {
    background: linear-gradient(90deg,#00ffff,#00ff88,#00ffff) !important;
    background-size: 200% 100% !important;
    animation: shimmer 1.8s linear infinite !important;
}
@keyframes shimmer {
    0%  { background-position:200% 0; }
    100%{ background-position:-200% 0; }
}

/* ── Corner bracket decoration on main header banner ── */
.hero-banner {
    position:relative;
}
.hero-banner::before,.hero-banner::after {
    content:"";
    position:absolute;
    width:22px; height:22px;
    border-color:rgba(0,255,255,.55);
    border-style:solid;
}
.hero-banner::before { top:-1px; left:-1px;  border-width:2px 0 0 2px; }
.hero-banner::after  { bottom:-1px; right:-1px; border-width:0 2px 2px 0; }

/* ── Dataframe glow ── */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(0,255,255,.18) !important;
    border-radius: 8px !important;
    box-shadow: 0 0 14px rgba(0,255,255,.07) !important;
    animation: expander-in .5s ease both;
}

/* ── Metric value count-up feel (scale pop) ── */
[data-testid="stMetricValue"] {
    animation: val-pop .6s cubic-bezier(.34,1.56,.64,1) both;
}
@keyframes val-pop {
    from{ transform:scale(.7); opacity:0; }
    to  { transform:scale(1);  opacity:1; }
}

/* ── Sidebar nav item highlight ── */
[data-testid="stSidebar"] [data-baseweb="select"] div:focus-within {
    box-shadow: 0 0 12px rgba(0,255,255,.35) !important;
}

/* ── Footer fade in ── */
.footer {
    animation: footer-fade 1.5s ease .8s both;
}
@keyframes footer-fade {
    from{ opacity:0; transform:translateY(10px); }
    to  { opacity:1; transform:translateY(0); }
}
</style>

<!-- ── Floating particle canvas (JS) ── -->
<canvas id="particle-canvas"></canvas>
<script>
(function(){
    var c=document.getElementById('particle-canvas');
    if(!c)return;
    var ctx=c.getContext('2d');
    var W=window.innerWidth,H=window.innerHeight;
    c.width=W; c.height=H;
    window.addEventListener('resize',function(){ W=window.innerWidth;H=window.innerHeight;c.width=W;c.height=H; });

    var N=55;
    var pts=[];
    for(var i=0;i<N;i++){
        pts.push({
            x:Math.random()*W, y:Math.random()*H,
            vx:(Math.random()-.5)*.38, vy:(Math.random()-.5)*.38,
            r:Math.random()*1.5+.5,
            a:Math.random()
        });
    }

    function draw(){
        ctx.clearRect(0,0,W,H);
        // Draw connecting lines
        for(var i=0;i<N;i++){
            for(var j=i+1;j<N;j++){
                var dx=pts[i].x-pts[j].x, dy=pts[i].y-pts[j].y;
                var dist=Math.sqrt(dx*dx+dy*dy);
                if(dist<130){
                    ctx.beginPath();
                    ctx.strokeStyle='rgba(0,255,255,'+(0.09*(1-dist/130))+')';
                    ctx.lineWidth=.5;
                    ctx.moveTo(pts[i].x,pts[i].y);
                    ctx.lineTo(pts[j].x,pts[j].y);
                    ctx.stroke();
                }
            }
        }
        // Draw dots
        for(var i=0;i<N;i++){
            ctx.beginPath();
            ctx.arc(pts[i].x,pts[i].y,pts[i].r,0,Math.PI*2);
            ctx.fillStyle='rgba(0,255,255,'+(pts[i].a*.7)+')';
            ctx.fill();
            pts[i].x+=pts[i].vx; pts[i].y+=pts[i].vy;
            if(pts[i].x<0||pts[i].x>W) pts[i].vx*=-1;
            if(pts[i].y<0||pts[i].y>H) pts[i].vy*=-1;
        }
        requestAnimationFrame(draw);
    }
    draw();
})();
</script>
""", unsafe_allow_html=True)

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
NETWORK_RESULTS_DIR = SCRIPT_DIR / "network_results"
NETWORK_HOSTS_FILE = SCRIPT_DIR / "network_hosts.txt"

# Exact keys written by scan.ps1, display name, enable param, disable param, warning
ALL_CHECKS = [
    ("firewall",        "🔥 Firewall",              "-EnableFirewall",  "-DisableFirewall",  "⚠️ Disabling firewall exposes your PC to network attacks!"),
    ("defender",        "🛡️ Windows Defender",       "-EnableDefender",  "-DisableDefender",  "⚠️ Disabling Defender leaves your PC unprotected against malware!"),
    ("smbv1",           "📡 SMBv1 Protocol",         "-DisableSMBv1",    "-EnableSMBv1",      "⚠️ Enabling SMBv1 exposes you to WannaCry-style ransomware!"),
    ("rdp",             "🖥️ Remote Desktop (RDP)",   "-EnableRDP",       "-DisableRDP",       "⚠️ Ensure strong passwords and NLA are enabled if using RDP!"),
    ("rdp",             "🔒 RDP — Secure (NLA)",     "-SecureRDP",       "-DisableRDP",       None),
    ("users",           "👤 User Accounts",          None,               None,                None),
    ("users",           "👻 Guest Account",          "-EnableGuest",     "-DisableGuest",     "⚠️ Enabling Guest account is a security risk!"),
    ("uac",             "🔑 UAC",                    "-EnableUAC",       "-DisableUAC",       "⚠️ Disabling UAC removes protection against unauthorised changes!"),
    ("usb_policy",      "💾 USB Storage",            "-UnrestrictUSB",   "-RestrictUSB",      None),
    ("startup",         "🚀 Startup Programs",       None,               None,                None),
    ("scheduled_tasks", "⏰ Scheduled Tasks",        None,               None,                None),
    ("services",        "⚙️ Critical Services",      None,               None,                None),
    ("updates",         "🔄 Windows Updates",        "-InstallUpdates",  None,                None),
    ("bitlocker",       "🔐 BitLocker",              "-EnableBitLocker", "-DisableBitLocker", "⚠️ Disabling BitLocker removes full drive encryption!"),
    ("network_shares",  "📂 Network Shares",         None,               None,                None),
    ("software_audit",  "📦 Software Audit",         None,               None,                None),
    ("system_info",     "🖥️ System Info",            None,               None,                None),
]

PAGES = ["🏠 DASHBOARD", "🔍 SECURITY SCAN", "🎛️ CONTROL CENTER", "📊 REPORTS"]

# ─── HELPERS ──────────────────────────────────────────────────────────────────

NETWORK_PAGE = "LAN NETWORK"
NETWORK_DUMMY_MODE = True
if NETWORK_PAGE not in PAGES:
    PAGES.insert(3, NETWORK_PAGE)

def check_admin():
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False

def load_results(path: Path):
    """Load JSON — handles UTF-8 BOM, empty files, parse errors."""
    try:
        if not path.exists():
            return None
        raw = path.read_bytes()
        # Strip BOM if present
        if raw[:3] == b'\xef\xbb\xbf':
            raw = raw[3:]
        text = raw.decode('utf-8', errors='replace').strip()
        if not text:
            return None
        return json.loads(text)
    except Exception as e:
        st.error(f"Error loading {path.name}: {e}")
        return None

def run_scan():
    """Run scan.ps1 — success = file written with content."""
    script = SCRIPT_DIR / "scan.ps1"
    output = SCRIPT_DIR / "scan_results.json"
    if not script.exists():
        return False, "", f"scan.ps1 not found at:\n{script}"
    try:
        r = subprocess.run(
            ["powershell.exe", "-ExecutionPolicy", "Bypass",
             "-NoProfile", "-NonInteractive", "-File", str(script)],
            capture_output=True, text=True, timeout=180
        )
        file_ok = output.exists() and output.stat().st_size > 50
        return (r.returncode == 0 or file_ok), r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Scan timed out after 180s."
    except Exception as e:
        return False, "", str(e)

def run_fix(param: str):
    """Run fix.ps1 with a single switch parameter."""
    script = SCRIPT_DIR / "fix.ps1"
    if not script.exists():
        return False, "", f"fix.ps1 not found at:\n{script}"
    try:
        r = subprocess.run(
            ["powershell.exe", "-ExecutionPolicy", "Bypass",
             "-NoProfile", "-NonInteractive",
             "-File", str(script), param],
            capture_output=True, text=True, timeout=120
        )
        stdout = r.stdout or ""
        stderr = r.stderr or ""
        # fix.ps1 exits 1 if any action failed, 0 if all ok
        # Also treat as failure if stderr contains "ERROR" with no applied actions
        success = (r.returncode == 0)
        return success, stdout, stderr
    except subprocess.TimeoutExpired:
        return False, "", "PowerShell timed out after 120s — operation may still be running."
    except Exception as e:
        return False, "", str(e)

def _ps_quote(s: str) -> str:
    return (s or "").replace("'", "''")

def _safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", (s or "").strip())

def _extract_json_blob(text: str):
    if not text:
        return None
    i = text.find("{")
    j = text.rfind("}")
    if i == -1 or j == -1 or j <= i:
        return None
    return text[i:j + 1]

def _run_ps(command: str, timeout: int = 300):
    try:
        r = subprocess.run(
            ["powershell.exe", "-ExecutionPolicy", "Bypass",
             "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=timeout
        )
        return r.returncode == 0, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return False, "", f"PowerShell command timed out after {timeout}s."
    except Exception as e:
        return False, "", str(e)

def parse_hosts(text: str):
    hosts = []
    for line in (text or "").replace(",", "\n").splitlines():
        h = line.strip()
        if not h or h.startswith("#"):
            continue
        hosts.append(h)
    seen = set()
    out = []
    for h in hosts:
        k = h.lower()
        if k not in seen:
            seen.add(k)
            out.append(h)
    return out

def load_network_hosts():
    try:
        if not NETWORK_HOSTS_FILE.exists():
            return []
        text = NETWORK_HOSTS_FILE.read_text(encoding="utf-8", errors="ignore")
        return parse_hosts(text)
    except Exception:
        return []

def save_network_hosts(hosts):
    NETWORK_HOSTS_FILE.write_text("\n".join(hosts) + ("\n" if hosts else ""), encoding="utf-8")

def save_network_result(host: str, data: dict):
    NETWORK_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = NETWORK_RESULTS_DIR / f"{_safe_name(host)}_scan_results.json"
    out_file.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

def load_network_result(host: str):
    p = NETWORK_RESULTS_DIR / f"{_safe_name(host)}_scan_results.json"
    return load_results(p)

def _dummy_seed(host: str) -> int:
    return int(hashlib.md5((host or "host").encode("utf-8")).hexdigest()[:8], 16)

def _set_dummy_check(checks: dict, key: str, status: str, risk: str, recommendation: str, details=None):
    checks[key] = {
        "status": status,
        "details": details or {},
        "risk": risk,
        "recommendation": recommendation,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }

def _recompute_summary(data: dict):
    checks = data.get("checks", {})
    secure_keys = ["firewall", "defender", "smbv1", "rdp", "uac", "bitlocker", "updates",
                   "usb_policy", "services", "users", "startup", "scheduled_tasks", "network_shares"]
    secure_statuses = {"enabled", "secure", "updated", "restricted", "disabled"}
    vuln_statuses = {"disabled", "vulnerable", "pending", "review"}

    secure_count = sum(1 for k in secure_keys if (checks.get(k, {}).get("status") in secure_statuses))
    total = len(secure_keys)
    score = int(round((secure_count / total) * 100)) if total else 0
    vals = list(checks.values())

    data["summary"] = {
        "total_checks": total,
        "enabled_checks": secure_count,
        "vulnerable_checks": sum(1 for c in vals if c.get("status") in vuln_statuses),
        "security_score": score,
        "critical_risks": sum(1 for c in vals if c.get("risk") == "critical"),
        "high_risks": sum(1 for c in vals if c.get("risk") == "high"),
        "medium_risks": sum(1 for c in vals if c.get("risk") == "medium"),
        "low_risks": sum(1 for c in vals if c.get("risk") == "low"),
    }

def _build_dummy_scan(host: str):
    seed = _dummy_seed(host)
    checks = {}

    fw = seed % 2 == 0
    dfn = seed % 3 != 0
    smb_off = seed % 4 != 0
    rdp_on = seed % 5 == 0
    nla = seed % 7 != 0
    users_ok = seed % 6 != 0
    startup_ok = seed % 5 != 1
    tasks_ok = seed % 4 != 1
    services_ok = seed % 8 != 0
    usb_restricted = seed % 3 == 0
    updates_ok = seed % 4 != 2
    uac_on = seed % 5 != 2
    bitlocker_on = seed % 3 != 1
    shares_ok = seed % 4 != 3

    _set_dummy_check(checks, "firewall", "enabled" if fw else "disabled", "low" if fw else "critical",
                     "Firewall is enabled on all profiles" if fw else "Enable Windows Firewall immediately")
    _set_dummy_check(checks, "defender", "enabled" if dfn else "disabled", "low" if dfn else "critical",
                     "Defender is active" if dfn else "Enable Defender real-time protection")
    _set_dummy_check(checks, "smbv1", "disabled" if smb_off else "enabled", "low" if smb_off else "critical",
                     "SMBv1 is disabled" if smb_off else "Disable SMBv1 due to ransomware risk")
    _set_dummy_check(checks, "rdp", "enabled" if rdp_on else "disabled",
                     "high" if rdp_on and not nla else ("medium" if rdp_on else "low"),
                     "RDP enabled with NLA" if rdp_on and nla else ("RDP enabled without NLA" if rdp_on else "RDP is disabled"))
    _set_dummy_check(checks, "users", "secure" if users_ok else "review", "low" if users_ok else "medium",
                     "Accounts look secure" if users_ok else "Review admin count and password policies")
    _set_dummy_check(checks, "startup", "secure" if startup_ok else "review", "low" if startup_ok else "medium",
                     "Startup items look normal" if startup_ok else "Review suspicious startup entries")
    _set_dummy_check(checks, "scheduled_tasks", "secure" if tasks_ok else "review", "low" if tasks_ok else "medium",
                     "Scheduled tasks look normal" if tasks_ok else "Review non-Microsoft script tasks")
    _set_dummy_check(checks, "services", "secure" if services_ok else "vulnerable", "low" if services_ok else "high",
                     "Critical services are running" if services_ok else "Start critical security services")
    _set_dummy_check(checks, "usb_policy", "restricted" if usb_restricted else "unrestricted",
                     "low" if usb_restricted else "medium",
                     "USB storage is restricted" if usb_restricted else "Consider restricting USB storage")
    _set_dummy_check(checks, "software_audit", "info", "info", "Software inventory collected")
    _set_dummy_check(checks, "updates", "updated" if updates_ok else "pending", "low" if updates_ok else "medium",
                     "Windows is up to date" if updates_ok else "Install pending updates")
    _set_dummy_check(checks, "uac", "enabled" if uac_on else "disabled", "low" if uac_on else "high",
                     "UAC is enabled" if uac_on else "Enable UAC for better protection")
    _set_dummy_check(checks, "bitlocker", "enabled" if bitlocker_on else "disabled", "low" if bitlocker_on else "medium",
                     "BitLocker protection is on" if bitlocker_on else "Enable BitLocker encryption")
    _set_dummy_check(checks, "network_shares", "secure" if shares_ok else "review", "low" if shares_ok else "medium",
                     "No risky shares detected" if shares_ok else "Review open network shares")
    _set_dummy_check(checks, "system_info", "info", "info", "System information collected",
                     {"os": "Windows 11 Pro", "version": "23H2", "arch": "64-bit", "domain": "WORKGROUP"})

    data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hostname": host,
        "os_version": "Windows 11 Pro (simulated)",
        "scan_type": "network_dummy",
        "checks": checks,
    }
    _recompute_summary(data)
    return data

def run_remote_scan(host: str):
    if NETWORK_DUMMY_MODE:
        existing = load_network_result(host)
        if existing:
            return True, existing, f"[DUMMY] Loaded existing simulated scan for {host}", ""
        data = _build_dummy_scan(host)
        save_network_result(host, data)
        return True, data, f"[DUMMY] Generated simulated scan for {host}", ""

    scan_path = SCRIPT_DIR / "scan.ps1"
    if not scan_path.exists():
        return False, None, "", f"scan.ps1 not found at:\n{scan_path}"

    cmd = f"""
$ErrorActionPreference = 'Stop'
$hostName = '{_ps_quote(host)}'
$remoteDir = '$env:TEMP\\WinSecAgent'
$scanFile = '{_ps_quote(str(scan_path))}'
$session = $null
try {{
    $session = New-PSSession -ComputerName $hostName
    Invoke-Command -Session $session -ScriptBlock {{
        param($d)
        New-Item -Path $d -ItemType Directory -Force | Out-Null
    }} -ArgumentList $remoteDir | Out-Null
    Copy-Item -Path $scanFile -Destination ($remoteDir + '\\scan.ps1') -ToSession $session -Force
    $jsonText = Invoke-Command -Session $session -ScriptBlock {{
        param($d)
        powershell.exe -ExecutionPolicy Bypass -NoProfile -NonInteractive -File ($d + '\\scan.ps1') | Out-Null
        Get-Content -Path ($d + '\\scan_results.json') -Raw -ErrorAction Stop
    }} -ArgumentList $remoteDir
    $jsonText
}}
finally {{
    if ($session) {{ Remove-PSSession -Session $session }}
}}
"""
    ok, out, err = _run_ps(cmd, timeout=420)
    if not ok:
        return False, None, out, err

    blob = _extract_json_blob(out)
    if not blob:
        return False, None, out, "Remote scan finished but JSON payload was not returned."
    try:
        data = json.loads(blob)
        save_network_result(host, data)
        return True, data, out, ""
    except Exception as e:
        return False, None, out, f"Failed to parse remote JSON: {e}"

def run_remote_fix(host: str, param: str):
    if NETWORK_DUMMY_MODE:
        data = load_network_result(host) or _build_dummy_scan(host)
        checks = data.get("checks", {})

        def setc(k, status, risk, rec):
            _set_dummy_check(checks, k, status, risk, rec)

        if param == "-ApplyAll":
            setc("firewall", "enabled", "low", "Firewall is enabled on all profiles")
            setc("defender", "enabled", "low", "Defender is active")
            setc("smbv1", "disabled", "low", "SMBv1 is disabled")
            setc("rdp", "disabled", "low", "RDP is disabled")
            setc("uac", "enabled", "low", "UAC is enabled")
            setc("updates", "updated", "low", "Windows is up to date")
            setc("usb_policy", "restricted", "low", "USB storage is restricted")
            setc("services", "secure", "low", "Critical services are running")
            setc("users", "secure", "low", "Accounts look secure")
            setc("startup", "secure", "low", "Startup items look normal")
            setc("scheduled_tasks", "secure", "low", "Scheduled tasks look normal")
            setc("network_shares", "secure", "low", "No risky shares detected")
            setc("bitlocker", "enabled", "low", "BitLocker protection is on")
        elif param == "-EnableFirewall":
            setc("firewall", "enabled", "low", "Firewall is enabled on all profiles")
        elif param == "-DisableFirewall":
            setc("firewall", "disabled", "critical", "Firewall disabled (simulated risk)")
        elif param == "-EnableDefender":
            setc("defender", "enabled", "low", "Defender is active")
        elif param == "-DisableDefender":
            setc("defender", "disabled", "critical", "Defender disabled (simulated risk)")
        elif param == "-DisableSMBv1":
            setc("smbv1", "disabled", "low", "SMBv1 is disabled")
        elif param == "-EnableSMBv1":
            setc("smbv1", "enabled", "critical", "SMBv1 enabled (simulated risk)")
        elif param == "-EnableRDP":
            setc("rdp", "enabled", "medium", "RDP enabled")
        elif param == "-DisableRDP":
            setc("rdp", "disabled", "low", "RDP is disabled")
        elif param == "-SecureRDP":
            setc("rdp", "enabled", "medium", "RDP enabled with security settings")
        elif param == "-EnableGuest":
            setc("users", "review", "high", "Guest account enabled (simulated risk)")
        elif param == "-DisableGuest":
            setc("users", "secure", "low", "Guest account disabled")
        elif param == "-EnableUAC":
            setc("uac", "enabled", "low", "UAC is enabled")
        elif param == "-DisableUAC":
            setc("uac", "disabled", "high", "UAC is disabled (simulated risk)")
        elif param == "-RestrictUSB":
            setc("usb_policy", "restricted", "low", "USB storage is restricted")
        elif param == "-UnrestrictUSB":
            setc("usb_policy", "unrestricted", "medium", "USB storage unrestricted")
        elif param == "-EnableBitLocker":
            setc("bitlocker", "enabled", "low", "BitLocker protection is on")
        elif param == "-DisableBitLocker":
            setc("bitlocker", "disabled", "medium", "BitLocker disabled")
        elif param == "-InstallUpdates":
            setc("updates", "updated", "low", "Windows is up to date")

        data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _recompute_summary(data)
        save_network_result(host, data)
        return True, f"[DUMMY] Applied {param} on {host}", ""

    fix_path = SCRIPT_DIR / "fix.ps1"
    if not fix_path.exists():
        return False, "", f"fix.ps1 not found at:\n{fix_path}"

    cmd = f"""
$ErrorActionPreference = 'Stop'
$hostName = '{_ps_quote(host)}'
$remoteDir = '$env:TEMP\\WinSecAgent'
$fixFile = '{_ps_quote(str(fix_path))}'
$switch = '{_ps_quote(param)}'
$session = $null
try {{
    $session = New-PSSession -ComputerName $hostName
    Invoke-Command -Session $session -ScriptBlock {{
        param($d)
        New-Item -Path $d -ItemType Directory -Force | Out-Null
    }} -ArgumentList $remoteDir | Out-Null
    Copy-Item -Path $fixFile -Destination ($remoteDir + '\\fix.ps1') -ToSession $session -Force
    Invoke-Command -Session $session -ScriptBlock {{
        param($d, $sw)
        powershell.exe -ExecutionPolicy Bypass -NoProfile -NonInteractive -Command ("& '" + ($d + "\\fix.ps1") + "' " + $sw)
    }} -ArgumentList $remoteDir, $switch
}}
finally {{
    if ($session) {{ Remove-PSSession -Session $session }}
}}
"""
    return _run_ps(cmd, timeout=300)

def get_check(key: str) -> dict:
    if st.session_state.get('scan_results'):
        return st.session_state.scan_results.get('checks', {}).get(key) or {}
    return {}

def badge(status, risk, has_data=True) -> str:
    s = (status or '').lower().strip()
    r = (risk   or '').lower().strip()
    if not has_data:
        return '<span class="sb bunk">⏳ PENDING SCAN</span>'
    if s in ('enabled', 'secure', 'updated', 'restricted'):
        return '<span class="sb bok">✓ SECURE</span>'
    if s == 'disabled' and r == 'low':
        return '<span class="sb bok">✓ SECURE</span>'
    if r == 'critical':
        return '<span class="sb bcrit">⚠ CRITICAL</span>'
    if r == 'high':
        return '<span class="sb bwarn">! HIGH</span>'
    if r == 'medium':
        return '<span class="sb bwarn">~ MEDIUM</span>'
    if r == 'low':
        return '<span class="sb bok">✓ LOW RISK</span>'
    if r == 'info' or s in ('info', 'not_available'):
        return '<span class="sb binfo">ℹ INFO</span>'
    if s == 'review':
        return '<span class="sb bwarn">~ REVIEW</span>'
    if s:
        return f'<span class="sb bunk">{_html.escape(s.upper())}</span>'
    return '<span class="sb bunk">⏳ PENDING SCAN</span>'

def check_row(key: str, label: str, results: dict = None):
    """Always renders one row regardless of whether JSON has this key."""
    if results is None:
        d = get_check(key)
        has_scan = bool(st.session_state.get('scan_results'))
    else:
        d = (results.get('checks', {}).get(key) if isinstance(results, dict) else {}) or {}
        has_scan = bool(results)
    has_data = bool(d) and has_scan
    rec = str(d.get('recommendation') or ('Run a scan to check this parameter' if not has_scan else 'Check not reported by scanner'))
    b   = badge(d.get('status',''), d.get('risk',''), has_data=has_data)
    rec_safe = _html.escape(rec)
    if len(rec_safe) > 120:
        rec_safe = rec_safe[:120] + '…'
    st.markdown(
        f'<div class="crow">'
        f'  <div style="flex:1;min-width:0;">'
        f'    <div class="cname">{label}</div>'
        f'    <div class="crec">{rec_safe}</div>'
        f'  </div>'
        f'  <div style="margin-left:.9rem;flex-shrink:0;">{b}</div>'
        f'</div>',
        unsafe_allow_html=True
    )

# ─── SESSION STATE ────────────────────────────────────────────────────────────
if 'initialised' not in st.session_state:
    st.session_state.initialised = True
    NETWORK_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    st.session_state.scan_results = load_results(SCRIPT_DIR / "scan_results.json")
    st.session_state.network_hosts = load_network_hosts()
    st.session_state.network_results = {}
    st.session_state.network_logs = {}
    for _h in st.session_state.network_hosts:
        _loaded = load_network_result(_h)
        if _loaded:
            st.session_state.network_results[_h] = _loaded
    ts = (st.session_state.scan_results or {}).get('timestamp', '')
    try:
        st.session_state.last_scan_time = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
    except:
        st.session_state.last_scan_time = None
    st.session_state.page = PAGES[0]

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        "<div style='text-align:center;padding:.9rem 0 .4rem 0;'>"
        "<div style='font-family:Orbitron,monospace;font-size:1.45rem;color:#00ffff;"
        "text-shadow:0 0 14px rgba(0,255,255,.9);letter-spacing:4px;'>🛡️ WINSEC</div>"
        "<div style='font-family:\"Share Tech Mono\",monospace;font-size:.62rem;"
        "color:rgba(0,255,255,.5);letter-spacing:4px;margin-top:.25rem;'>AGENT ULTIMATE</div>"
        "</div>",
        unsafe_allow_html=True
    )
    st.markdown("---")

    # ── Navigation buttons — one click, always works ──
    st.markdown('<div class="shdr">NAVIGATION</div>', unsafe_allow_html=True)

    nav_items = [
        ("🏠  DASHBOARD",      "🏠 DASHBOARD"),
        ("🔍  SECURITY SCAN",  "🔍 SECURITY SCAN"),
        ("🎛️  CONTROL CENTER", "🎛️ CONTROL CENTER"),
        ("🌐  LAN NETWORK",    "LAN NETWORK"),
        ("📊  REPORTS",        "📊 REPORTS"),
    ]
    current_page = st.session_state.get('page', '🏠 DASHBOARD')

    # Find active index (1-based for CSS nth-child)
    active_idx = next((i+1 for i,(_, k) in enumerate(nav_items) if k == current_page), 1)

    # Render all buttons
    for nav_label, nav_key in nav_items:
        if st.button(nav_label, key=f"nav_{nav_key}", use_container_width=True):
            st.session_state.page = nav_key
            st.rerun()

    # Style all nav buttons + highlight the active one by nth-child position
    st.markdown(f"""
    <style>
    /* All sidebar nav buttons */
    [data-testid="stSidebar"] .stButton > button {{
        background: transparent !important;
        border: 1px solid rgba(0,255,255,.14) !important;
        color: rgba(0,255,255,.68) !important;
        text-align: left !important;
        font-family: 'Share Tech Mono', monospace !important;
        font-size: .82rem !important;
        letter-spacing: 1px !important;
        transition: all .18s ease !important;
        margin-bottom: 2px !important;
        border-radius: 6px !important;
    }}
    [data-testid="stSidebar"] .stButton > button:hover {{
        background: rgba(0,255,255,.07) !important;
        border-color: rgba(0,255,255,.45) !important;
        color: #00ffff !important;
        transform: translateX(3px) !important;
    }}
    /* Active nav button — nth-child targets button wrapper divs */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] > div > div > [data-testid="stButton"]:nth-of-type({active_idx}) > button,
    [data-testid="stSidebar"] .stButton:nth-of-type({active_idx}) > button {{
        background: rgba(0,255,255,.13) !important;
        border: 1px solid rgba(0,255,255,.8) !important;
        color: #00ffff !important;
        font-weight: 700 !important;
        box-shadow: 0 0 10px rgba(0,255,255,.22), inset 0 0 8px rgba(0,255,255,.06) !important;
        transform: translateX(3px) !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    page = st.session_state.get('page', '🏠 DASHBOARD')

    st.markdown("---")
    st.markdown('<div class="shdr">SYSTEM STATUS</div>', unsafe_allow_html=True)

    hostname = os.environ.get('COMPUTERNAME', 'UNKNOWN')
    is_admin = check_admin()
    c1, c2 = st.columns(2)
    with c1: st.metric("MACHINE", hostname[:9])
    with c2: st.metric("ADMIN",   "YES" if is_admin else "NO")

    sr = st.session_state.get('scan_results')
    if sr:
        summ = sr.get('summary', {})
        c3, c4 = st.columns(2)
        with c3: st.metric("SCORE",    f"{summ.get('security_score', 0)}%")
        with c4: st.metric("CRITICAL", str(summ.get('critical_risks', 0)))

    lst = st.session_state.get('last_scan_time')
    if lst:
        mins = int((datetime.now() - lst).total_seconds() / 60)
        st.metric("LAST SCAN", f"{mins}m ago" if mins < 60 else f"{mins//60}h ago")
    else:
        st.metric("LAST SCAN", "NEVER")

    st.markdown("---")
    st.markdown('<div class="shdr">QUICK ACTIONS</div>', unsafe_allow_html=True)

    if st.button("🚀 RUN SCAN NOW", use_container_width=True):
        st.session_state.page = "🔍 SECURITY SCAN"
        st.session_state.auto_scan = True
        st.rerun()

    if st.button("🔄 RELOAD RESULTS", use_container_width=True):
        loaded = load_results(SCRIPT_DIR / "scan_results.json")
        if loaded:
            st.session_state.scan_results = loaded
            try:
                st.session_state.last_scan_time = datetime.strptime(
                    loaded.get('timestamp',''), "%Y-%m-%d %H:%M:%S")
            except:
                st.session_state.last_scan_time = datetime.now()
            st.success("Reloaded!")
        else:
            st.warning("scan_results.json not found. Run a scan first.")
        st.rerun()

    if not is_admin:
        st.warning("Run as Administrator for full functionality.")

# ─── PAGE: DASHBOARD ──────────────────────────────────────────────────────────
if page == "🏠 DASHBOARD":

    sr    = st.session_state.get('scan_results') or {}
    summ  = sr.get('summary', {})
    score = summ.get('security_score', 0)
    crit  = summ.get('critical_risks', 0)
    high  = summ.get('high_risks', 0)
    med   = summ.get('medium_risks', 0)
    low_r = summ.get('low_risks', 0)
    enc   = summ.get('enabled_checks', 0)
    tot   = summ.get('total_checks', 0)
    sc    = "#00ff88" if score >= 80 else "#ffaa00" if score >= 60 else "#ff4444"
    ts    = sr.get('timestamp', 'N/A')
    tp    = ts.split() if ts != 'N/A' else ['—', '—']
    hostname_disp = sr.get('hostname', os.environ.get('COMPUTERNAME', 'THIS PC'))

    # ── Hero Banner ──
    threat_level = "LOW" if score >= 80 else "MEDIUM" if score >= 60 else "HIGH" if score >= 40 else "CRITICAL"
    tl_color     = "#00ff88" if score >= 80 else "#ffaa00" if score >= 60 else "#ff6600" if score >= 40 else "#ff3333"
    st.markdown(
        f"<div class='hero-banner' style='text-align:center;padding:1.8rem 1.6rem;"
        f"background:linear-gradient(135deg,rgba(0,20,80,.18),rgba(0,255,255,.04),rgba(0,20,80,.18));"
        f"border-radius:16px;border:1px solid rgba(0,255,255,.22);margin-bottom:1.4rem;position:relative;"
        f"box-shadow:0 0 40px rgba(0,255,255,.06),inset 0 0 60px rgba(0,0,40,.3);'>"
        f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.65rem;color:rgba(0,255,255,.5);"
        f"letter-spacing:5px;margin-bottom:.5rem;'>WINSEC-AGENT // ACTIVE MONITORING</div>"
        f"<h1 style='font-size:1.9rem;margin:0;letter-spacing:4px;'>🛡️ WINDOWS SECURITY COMMAND CENTER</h1>"
        f"<div style='margin-top:.7rem;display:flex;justify-content:center;gap:2rem;flex-wrap:wrap;'>"
        f"<span style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;color:rgba(0,255,255,.6);'>"
        f"🖥️ HOST: <b style='color:#00ffff;'>{hostname_disp}</b></span>"
        f"<span style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;color:rgba(0,255,255,.6);'>"
        f"🕐 LAST SCAN: <b style='color:#00ffff;'>{ts}</b></span>"
        f"<span style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
        f"color:rgba(0,255,255,.6);'>⚡ THREAT LEVEL: <b style='color:{tl_color};'>{threat_level}</b></span>"
        f"</div></div>",
        unsafe_allow_html=True
    )

    # ── Top KPI cards ──
    c1, c2, c3, c4, c5 = st.columns(5)
    kpi_data = [
        (c1, "SECURITY SCORE",   f"{score}%",      f"{enc}/{tot} SECURED",           sc,       "🎯"),
        (c2, "CRITICAL THREATS", str(crit),         "IMMEDIATE ACTION" if crit else "ALL CLEAR","#ff3333","🔴"),
        (c3, "HIGH PRIORITY",    str(high),         "NEEDS ATTENTION" if high else "ALL CLEAR",  "#ff8800","🟠"),
        (c4, "MEDIUM RISKS",     str(med),          "MONITOR THESE" if med else "ALL CLEAR",     "#ffcc00","🟡"),
        (c5, "CHECKS PASSED",    f"{enc}/{tot}",    f"{score}% COMPLIANT",            "#00ffcc","✅"),
    ]
    for col, label, val, sub, color, icon in kpi_data:
        with col:
            bar_pct = score if label == "SECURITY SCORE" else (int(val.split('/')[0]) / max(int(val.split('/')[1]),1)*100 if '/' in val else 0)
            st.markdown(
                f'<div class="mcard" style="border-color:rgba(0,255,255,.18);min-height:110px;">'
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start;">'
                f'<div class="mlabel">{label}</div>'
                f'<span style="font-size:1.1rem;">{icon}</span>'
                f'</div>'
                f'<div class="mval" style="color:{color};font-size:{"1.9rem" if label not in ("CHECKS PASSED","LAST SCAN") else "1.45rem"};">{val}</div>'
                f'<div class="msub" style="color:{color};">{sub}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

    st.markdown("<div style='height:.8rem;'></div>", unsafe_allow_html=True)

    # ── Row 2: Score ring chart + Risk breakdown bar + Threat summary ──
    col_gauge, col_bar, col_summary = st.columns([1.2, 1.5, 1.3])

    with col_gauge:
        checks = sr.get('checks', {}) if sr else {}
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=score,
            title={'text': "SECURITY SCORE", 'font': {'color': '#00ffff', 'family': 'Share Tech Mono', 'size': 12}},
            gauge={
                'axis': {'range': [0, 100], 'tickcolor': '#00ffff', 'tickfont': {'color':'#00ffff','size':9}},
                'bar': {'color': sc, 'thickness': 0.26},
                'bgcolor': 'rgba(0,0,0,0)',
                'bordercolor': 'rgba(0,255,255,.15)',
                'steps': [
                    {'range': [0,  40], 'color': 'rgba(255,30,30,.12)'},
                    {'range': [40, 60], 'color': 'rgba(255,100,0,.10)'},
                    {'range': [60, 80], 'color': 'rgba(255,200,0,.09)'},
                    {'range': [80,100], 'color': 'rgba(0,255,100,.08)'},
                ],
                'threshold': {'line': {'color': sc, 'width': 3}, 'thickness': .85, 'value': score}
            },
            number={'font': {'color': sc, 'family': 'Share Tech Mono', 'size': 36}, 'suffix': '%'}
        ))
        fig_gauge.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#00ffff', family='Share Tech Mono'),
            height=230, margin=dict(t=30, b=10, l=20, r=20)
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_bar:
        risk_labels = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW / SECURE']
        risk_vals   = [crit, high, med, low_r]
        risk_colors = ['#ff3333', '#ff8800', '#ffcc00', '#00ff88']
        fig_bar = go.Figure(go.Bar(
            x=risk_vals, y=risk_labels, orientation='h',
            marker=dict(color=risk_colors,
                        line=dict(color=['rgba(255,51,51,.5)','rgba(255,136,0,.5)',
                                         'rgba(255,204,0,.5)','rgba(0,255,136,.5)'], width=1)),
            text=[str(v) if v else '' for v in risk_vals],
            textposition='outside',
            textfont=dict(color='#00ffff', family='Share Tech Mono', size=11),
        ))
        fig_bar.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#00ffff', family='Share Tech Mono', size=10),
            height=230, margin=dict(t=28, b=10, l=10, r=40),
            title=dict(text='RISK BREAKDOWN', font=dict(size=11, color='#00ffff')),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                       color='#00ffff'),
            yaxis=dict(showgrid=False, color='#00ffcc'),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_summary:
        # Quick threat summary cards
        st.markdown('<div class="shdr" style="margin-top:0;">THREAT SUMMARY</div>', unsafe_allow_html=True)
        checks = sr.get('checks', {}) if sr else {}
        critical_items = [(k,v) for k,v in checks.items() if v.get('risk') == 'critical']
        high_items     = [(k,v) for k,v in checks.items() if v.get('risk') == 'high']
        if not sr:
            st.markdown(
                "<div style='padding:1rem;text-align:center;color:rgba(0,255,255,.4);"
                "font-family:\"Share Tech Mono\",monospace;font-size:.75rem;border:1px dashed rgba(0,255,255,.15);"
                "border-radius:8px;'>⏳ NO SCAN DATA<br><br>Run a scan to<br>see threats</div>",
                unsafe_allow_html=True
            )
        elif not critical_items and not high_items:
            st.markdown(
                "<div style='padding:1rem;text-align:center;color:#00ff88;"
                "font-family:\"Share Tech Mono\",monospace;font-size:.8rem;border:1px solid rgba(0,255,136,.3);"
                "border-radius:8px;background:rgba(0,255,136,.04);'>🎉 NO CRITICAL<br>OR HIGH THREATS<br><br>"
                "<span style=\"font-size:.7rem;color:rgba(0,255,136,.6);\">System looks good!</span></div>",
                unsafe_allow_html=True
            )
        else:
            for k, v in (critical_items + high_items)[:5]:
                risk_c = '#ff3333' if v.get('risk') == 'critical' else '#ff8800'
                icon   = '🔴' if v.get('risk') == 'critical' else '🟠'
                label_map = {entry[0]: entry[1] for entry in ALL_CHECKS}
                lbl = label_map.get(k, k.replace('_',' ').upper())
                st.markdown(
                    f"<div style='padding:.45rem .7rem;margin:.22rem 0;border-left:3px solid {risk_c};"
                    f"background:rgba(255,50,50,.04);border-radius:0 6px 6px 0;"
                    f"font-family:\"Share Tech Mono\",monospace;font-size:.72rem;'>"
                    f"<span style='color:{risk_c};'>{icon} {lbl}</span><br>"
                    f"<span style='color:rgba(200,220,240,.55);font-size:.65rem;'>"
                    f"{(v.get('recommendation','') or '')[:55]}…</span></div>",
                    unsafe_allow_html=True
                )

    # ── Row 3: All security checks ──
    st.markdown("<div style='height:.4rem;'></div>", unsafe_allow_html=True)
    st.markdown('<div class="shdr">ALL SECURITY CHECKS</div>', unsafe_allow_html=True)

    # Split checks into 2 columns for a tighter layout
    seen = set()
    unique_checks = []
    for key, label, *_ in ALL_CHECKS:
        if key not in seen:
            seen.add(key)
            unique_checks.append((key, label))

    col_l, col_r = st.columns(2)
    mid = (len(unique_checks) + 1) // 2
    for i, (key, label) in enumerate(unique_checks):
        with col_l if i < mid else col_r:
            check_row(key, label)

    if not sr:
        st.warning("No scan data yet — click **🚀 RUN SCAN NOW** in the sidebar to begin.")

# ─── PAGE: SECURITY SCAN ──────────────────────────────────────────────────────
elif page == "🔍 SECURITY SCAN":
    st.markdown("<h2>🔍 SECURITY SCAN</h2>", unsafe_allow_html=True)

    scan_exists = (SCRIPT_DIR / "scan.ps1").exists()
    if scan_exists:
        st.info(f"Script found: {SCRIPT_DIR / 'scan.ps1'}")
    else:
        st.error(f"scan.ps1 NOT FOUND in: {SCRIPT_DIR}\nMake sure scan.ps1 is in the same folder as this dashboard.")

    c_btn, c_info = st.columns([1, 3])
    with c_btn:
        run_btn = st.button("🚀 START SCAN", use_container_width=True, disabled=not scan_exists)
    with c_info:
        st.markdown("Scans 15 security categories · ~30–90 seconds · Requires Administrator")

    if st.session_state.pop('auto_scan', False) and scan_exists:
        run_btn = True

    LABELS = ["Firewall","Windows Defender","SMBv1","RDP","User Accounts",
              "Startup Programs","Scheduled Tasks","Services","USB Policy",
              "Software Audit","Windows Updates","UAC","BitLocker",
              "Network Shares","System Info"]

    if run_btn and scan_exists:
        # Activate scanline animation on body
        st.markdown("<script>document.body.classList.add('scanning');</script>", unsafe_allow_html=True)
        prog  = st.progress(0, text="Initializing scan…")
        sbox  = st.empty()
        state = {"done": False, "ok": False, "out": "", "err": ""}

        def _do_scan():
            ok, o, e = run_scan()
            state.update({"done": True, "ok": ok, "out": o, "err": e})

        threading.Thread(target=_do_scan, daemon=True).start()

        step = 0
        while not state["done"]:
            pct = min(step * 7, 92)
            lbl = LABELS[min(step, len(LABELS) - 1)]
            prog.progress(pct, text=f"▶ {pct}%  —  Checking {lbl}…")
            step += 1
            time.sleep(2)

        prog.progress(100, text="✅ 100%  —  Scan complete!")
        # Deactivate scanline
        st.markdown("<script>document.body.classList.remove('scanning');</script>", unsafe_allow_html=True)
        time.sleep(0.4)

        # Always try to load — PS may exit non-zero on non-fatal warnings
        loaded = load_results(SCRIPT_DIR / "scan_results.json")
        if loaded:
            st.session_state.scan_results = loaded
            st.session_state.last_scan_time = datetime.now()
            sbox.success("✅ Scan complete! Results loaded.")
            time.sleep(0.5)
            st.rerun()
        else:
            sbox.error("❌ Results file not found or empty. See output below.")

        if state["out"]:
            with st.expander("📄 PowerShell Output"):
                st.code(state["out"], language="text")
        if state["err"]:
            with st.expander("⚠️ Errors"):
                st.code(state["err"], language="text")

    st.markdown("---")
    st.markdown('<div class="shdr">ALL 15 CHECKS — CURRENT STATUS</div>', unsafe_allow_html=True)
    seen = set()
    for key, label, *_ in ALL_CHECKS:
        if key not in seen:
            seen.add(key)
            check_row(key, label)

# ─── PAGE: CONTROL CENTER ─────────────────────────────────────────────────────
elif page == "🎛️ CONTROL CENTER":
    st.markdown("<h2>🎛️ CONTROL CENTER</h2>", unsafe_allow_html=True)

    fix_exists = (SCRIPT_DIR / "fix.ps1").exists()
    has_scan   = bool(st.session_state.get('scan_results'))

    # Status banner
    if fix_exists and has_scan:
        st.success("✅ fix.ps1 ready · Scan data loaded — all controls active")
    elif fix_exists and not has_scan:
        st.warning("⚠️ fix.ps1 ready but no scan data — run a scan first to see current status")
    elif not fix_exists:
        st.error(f"❌ fix.ps1 NOT FOUND in: {SCRIPT_DIR} — controls disabled")

    st.markdown("Enable or disable each security feature. Changes apply immediately via PowerShell.")
    st.markdown("---")

    # Group checks: actionable vs monitor-only
    seen_keys = set()
    actionable_rows = []
    monitor_rows    = []
    for key, label, en_param, dis_param, warn in ALL_CHECKS:
        if en_param or dis_param:
            actionable_rows.append((key, label, en_param, dis_param, warn))
        else:
            if key not in seen_keys:
                monitor_rows.append((key, label))
        seen_keys.add(key)

    st.markdown('<div class="shdr">SECURITY CONTROLS</div>', unsafe_allow_html=True)

    for row_idx, (key, label, en_param, dis_param, warn) in enumerate(actionable_rows):
        d        = get_check(key)
        has_data = bool(d) and has_scan
        rec      = str(d.get('recommendation') or ('Run a scan to see current status' if not has_scan else 'Status not reported by scanner'))
        b        = badge(d.get('status', ''), d.get('risk', ''), has_data=has_data)

        col_info, col_en, col_dis = st.columns([5, 1.4, 1.4])

        with col_info:
            st.markdown(
                f'<div class="frow" style="margin-bottom:0;">'
                f'<div class="flabel">{label} &nbsp; {b}</div>'
                f'<div class="fdesc">{_html.escape(rec[:130])}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

        with col_en:
            st.markdown("<div style='height:.55rem;'></div>", unsafe_allow_html=True)
            if en_param:
                st.markdown('<div class="btn-en">', unsafe_allow_html=True)
                if st.button("✅ ENABLE", key=f"en_{row_idx}_{key}_{en_param}", disabled=not fix_exists, use_container_width=True):
                    with st.spinner(f"Applying {en_param}…"):
                        ok, out, err = run_fix(en_param)
                    # Re-scan immediately to get real new status
                    new_results = None
                    with st.spinner("Re-scanning to verify…"):
                        _ok2, _o2, _e2 = run_scan()
                        if _ok2:
                            new_results = load_results(SCRIPT_DIR / "scan_results.json")
                            if new_results:
                                st.session_state.scan_results = new_results
                    new_d    = (new_results or {}).get('checks', {}).get(key, {}) if new_results else {}
                    new_stat = new_d.get('status', '—').upper() if new_d else '—'
                    new_rec  = new_d.get('recommendation', '') if new_d else ''
                    if ok:
                        st.markdown(
                            f"<div style='padding:.55rem .8rem;margin:.3rem 0;border-left:3px solid #00ff88;"
                            f"background:rgba(0,255,136,.06);border-radius:0 6px 6px 0;'>"
                            f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
                            f"color:#00ff88;'>✅ {label} — ACTION APPLIED</div>"
                            f"<div style='font-size:.65rem;color:rgba(0,255,136,.7);margin-top:.15rem;'>"
                            f"Status: <b>{new_stat}</b> · {new_rec[:80]}</div></div>",
                            unsafe_allow_html=True
                        )
                    else:
                        err_msg = (err or out or 'Unknown error')[:200]
                        st.markdown(
                            f"<div style='padding:.55rem .8rem;margin:.3rem 0;border-left:3px solid #ff4444;"
                            f"background:rgba(255,50,50,.06);border-radius:0 6px 6px 0;'>"
                            f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
                            f"color:#ff4444;'>❌ {label} — FAILED</div>"
                            f"<div style='font-size:.62rem;color:rgba(255,100,100,.7);margin-top:.15rem;'>"
                            f"{_html.escape(err_msg)}</div></div>",
                            unsafe_allow_html=True
                        )
                    if out:
                        with st.expander("PowerShell Output"):
                            st.code(out, language="text")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)

        with col_dis:
            st.markdown("<div style='height:.55rem;'></div>", unsafe_allow_html=True)
            if dis_param:
                st.markdown('<div class="btn-dis">', unsafe_allow_html=True)
                if st.button("🚫 DISABLE", key=f"dis_{row_idx}_{key}_{dis_param}", disabled=not fix_exists, use_container_width=True):
                    if warn:
                        st.markdown(
                            f"<div style='padding:.45rem .7rem;margin:.2rem 0;border-left:3px solid #ffaa00;"
                            f"background:rgba(255,170,0,.06);border-radius:0 6px 6px 0;"
                            f"font-family:\"Share Tech Mono\",monospace;font-size:.7rem;color:#ffaa00;'>"
                            f"⚠️ {warn}</div>",
                            unsafe_allow_html=True
                        )
                    with st.spinner(f"Applying {dis_param}…"):
                        ok, out, err = run_fix(dis_param)
                    # Re-scan immediately to get real new status
                    new_results = None
                    with st.spinner("Re-scanning to verify…"):
                        _ok2, _o2, _e2 = run_scan()
                        if _ok2:
                            new_results = load_results(SCRIPT_DIR / "scan_results.json")
                            if new_results:
                                st.session_state.scan_results = new_results
                    new_d    = (new_results or {}).get('checks', {}).get(key, {}) if new_results else {}
                    new_stat = new_d.get('status', '—').upper() if new_d else '—'
                    new_rec  = new_d.get('recommendation', '') if new_d else ''
                    if ok:
                        st.markdown(
                            f"<div style='padding:.55rem .8rem;margin:.3rem 0;border-left:3px solid #ffaa00;"
                            f"background:rgba(255,170,0,.06);border-radius:0 6px 6px 0;'>"
                            f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
                            f"color:#ffaa00;'>⚠️ {label} — DISABLED</div>"
                            f"<div style='font-size:.65rem;color:rgba(255,180,0,.7);margin-top:.15rem;'>"
                            f"Status: <b>{new_stat}</b> · {new_rec[:80]}</div></div>",
                            unsafe_allow_html=True
                        )
                    else:
                        err_msg = (err or out or 'Unknown error')[:200]
                        st.markdown(
                            f"<div style='padding:.55rem .8rem;margin:.3rem 0;border-left:3px solid #ff4444;"
                            f"background:rgba(255,50,50,.06);border-radius:0 6px 6px 0;'>"
                            f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
                            f"color:#ff4444;'>❌ {label} — FAILED</div>"
                            f"<div style='font-size:.62rem;color:rgba(255,100,100,.7);margin-top:.15rem;'>"
                            f"{_html.escape(err_msg)}</div></div>",
                            unsafe_allow_html=True
                        )
                    if out:
                        with st.expander("PowerShell Output"):
                            st.code(out, language="text")
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)

        st.markdown("<div style='height:.18rem;'></div>", unsafe_allow_html=True)

    # Monitor-only section
    if monitor_rows:
        st.markdown('<div class="shdr">MONITOR-ONLY CHECKS</div>', unsafe_allow_html=True)
        st.markdown(
            "<div style='font-family:\"Share Tech Mono\",monospace;font-size:.7rem;"
            "color:rgba(0,255,255,.4);margin-bottom:.6rem;letter-spacing:1px;'>"
            "These checks are read-only — they report status from the scan but have no automated fix action.</div>",
            unsafe_allow_html=True
        )
        col_l, col_r = st.columns(2)
        for i, (key, label) in enumerate(monitor_rows):
            with col_l if i % 2 == 0 else col_r:
                check_row(key, label)

    st.markdown("---")
    st.markdown('<div class="shdr">ONE-CLICK ALL FIXES</div>', unsafe_allow_html=True)
    st.markdown('<div class="btn-en">', unsafe_allow_html=True)
    if st.button("⚡ APPLY ALL RECOMMENDED FIXES", use_container_width=True, disabled=not fix_exists):
        with st.spinner("Applying all recommended fixes…"):
            ok, out, err = run_fix("-ApplyAll")
        with st.spinner("Re-scanning to verify all changes…"):
            _ok2, _o2, _e2 = run_scan()
            if _ok2:
                new_r = load_results(SCRIPT_DIR / "scan_results.json")
                if new_r: st.session_state.scan_results = new_r
        if ok:
            new_score = (st.session_state.get('scan_results') or {}).get('summary', {}).get('security_score', '—')
            new_crit  = (st.session_state.get('scan_results') or {}).get('summary', {}).get('critical_risks', '—')
            st.markdown(
                f"<div style='padding:.7rem 1rem;border-left:3px solid #00ff88;"
                f"background:rgba(0,255,136,.06);border-radius:0 8px 8px 0;'>"
                f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.82rem;color:#00ff88;'>"
                f"✅ ALL FIXES APPLIED SUCCESSFULLY</div>"
                f"<div style='font-size:.68rem;color:rgba(0,255,136,.7);margin-top:.2rem;'>"
                f"New score: <b>{new_score}%</b> · Critical risks: <b>{new_crit}</b></div></div>",
                unsafe_allow_html=True
            )
        else:
            err_msg = (err or out or 'Unknown error')[:300]
            st.markdown(
                f"<div style='padding:.7rem 1rem;border-left:3px solid #ff4444;"
                f"background:rgba(255,50,50,.06);border-radius:0 8px 8px 0;'>"
                f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.82rem;color:#ff4444;'>"
                f"❌ SOME FIXES FAILED — Admin rights required for all actions</div>"
                f"<div style='font-size:.65rem;color:rgba(255,100,100,.7);margin-top:.2rem;'>"
                f"{_html.escape(err_msg)}</div></div>",
                unsafe_allow_html=True
            )
        if out:
            with st.expander("Full PowerShell Output"):
                st.code(out, language="text")
    st.markdown('</div>', unsafe_allow_html=True)

# ─── PAGE: REPORTS ────────────────────────────────────────────────────────────
elif page == NETWORK_PAGE:
    st.markdown("<h2>🌐 LAN NETWORK</h2>", unsafe_allow_html=True)

    if NETWORK_DUMMY_MODE:
        st.warning("⚠️ Demo mode — results are simulated. Disable NETWORK_DUMMY_MODE for live scanning.")
    else:
        st.caption("Prerequisites: WinRM enabled on targets, firewall allows remoting, administrator rights on targets.")

    # ── Host list input ──
    with st.expander("⚙️ MANAGE HOST LIST", expanded=not bool(st.session_state.get("network_hosts"))):
        host_text = st.text_area(
            "Enter hostnames or IPs — one per line or comma separated",
            value="\n".join(st.session_state.get("network_hosts", [])),
            height=100, placeholder="192.168.1.10\n192.168.1.11\nPC-OFFICE-01"
        )
        ca, cb = st.columns(2)
        with ca:
            if st.button("💾 SAVE HOST LIST", use_container_width=True):
                hosts_new = parse_hosts(host_text)
                st.session_state.network_hosts = hosts_new
                save_network_hosts(hosts_new)
                for _h in hosts_new:
                    if _h not in st.session_state.network_results:
                        _loaded = load_network_result(_h)
                        if _loaded:
                            st.session_state.network_results[_h] = _loaded
                st.success(f"✅ Saved {len(hosts_new)} host(s).")
                st.rerun()
        with cb:
            if st.button("🔍 SCAN ALL HOSTS", use_container_width=True):
                st.session_state['_scan_all_trigger'] = True
                st.rerun()

    hosts = st.session_state.get("network_hosts", [])
    if not hosts:
        st.markdown(
            "<div style='text-align:center;padding:2.5rem;border:1px dashed rgba(0,255,255,.18);"
            "border-radius:12px;margin-top:1rem;'>"
            "<div style='font-size:2.5rem;'>🌐</div>"
            "<div style='font-family:\"Share Tech Mono\",monospace;color:rgba(0,255,255,.5);"
            "font-size:.85rem;margin-top:.8rem;letter-spacing:3px;'>NO HOSTS CONFIGURED</div>"
            "<div style='color:rgba(180,210,240,.45);font-size:.75rem;margin-top:.4rem;'>"
            "Add hostnames or IPs above and click SAVE HOST LIST.</div></div>",
            unsafe_allow_html=True
        )
    else:
        # Handle scan-all trigger
        if st.session_state.pop('_scan_all_trigger', False):
            prog = st.progress(0, text="Initializing network scan…")
            st.markdown("<script>document.body.classList.add('scanning');</script>", unsafe_allow_html=True)
            for i, host in enumerate(hosts, start=1):
                pct = int((i - 1) * 100 / max(len(hosts), 1))
                prog.progress(pct, text=f"▶ {pct}%  —  Scanning {host}…")
                ok, data, out, err = run_remote_scan(host)
                if ok and data:
                    st.session_state.network_results[host] = data
                    st.session_state.network_logs[host] = {"scan_out": out[-2000:], "scan_err": ""}
                else:
                    st.session_state.network_logs[host] = {"scan_out": out[-2000:], "scan_err": (err or "unknown error")[-2000:]}
            prog.progress(100, text="✅ 100%  —  Network scan complete!")
            st.markdown("<script>document.body.classList.remove('scanning');</script>", unsafe_allow_html=True)
            st.rerun()

        # ── Fleet overview cards (one per host) ──
        st.markdown('<div class="shdr">FLEET MACHINES</div>', unsafe_allow_html=True)

        for host in hosts:
            hkey = _safe_name(host)
            res  = st.session_state.network_results.get(host) or load_network_result(host)
            logs = st.session_state.network_logs.get(host, {})

            if res:
                summ    = res.get("summary", {})
                score   = summ.get('security_score', 0)
                crit    = summ.get('critical_risks', 0)
                high    = summ.get('high_risks', 0)
                med     = summ.get('medium_risks', 0)
                enc     = summ.get('enabled_checks', 0)
                tot     = summ.get('total_checks', 0)
                sc      = "#00ff88" if score >= 80 else "#ffaa00" if score >= 60 else "#ff4444"
                ts      = res.get('timestamp', '—')
                grade   = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 60 else "D" if score >= 40 else "F"
                gc      = "#00ff88" if grade in ("A","B") else "#ffaa00" if grade == "C" else "#ff4444"
                host_os = res.get('os_version', '')[:28]
                status_dot = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
            else:
                score = crit = high = med = enc = tot = 0
                sc = gc = "#666"; ts = "Not scanned"; grade = "—"; host_os = ""; status_dot = "⚪"

            # Machine card header — always visible
            with st.expander(
                f"{status_dot}  {host}  {'·  Score: ' + str(score) + '%  ·  Critical: ' + str(crit) + '  ·  Grade: ' + grade if res else '·  Not scanned yet'}",
                expanded=False
            ):
                if res:
                    # ── KPI strip ──
                    st.markdown(
                        f"<div style='display:flex;gap:.8rem;padding:.8rem 1rem;margin-bottom:.7rem;"
                        f"background:linear-gradient(135deg,rgba(0,20,80,.18),rgba(0,255,255,.03));"
                        f"border:1px solid rgba(0,255,255,.15);border-radius:10px;flex-wrap:wrap;align-items:center;'>"
                        f"<div style='text-align:center;min-width:52px;'>"
                        f"<div style='font-family:\"Orbitron\",monospace;font-size:2.2rem;font-weight:700;"
                        f"color:{gc};line-height:1;'>{grade}</div>"
                        f"<div style='font-size:.5rem;color:rgba(0,255,255,.4);letter-spacing:2px;'>GRADE</div></div>"
                        f"<div style='flex:1;min-width:130px;'>"
                        f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.82rem;color:#00ffcc;'>{host}</div>"
                        f"<div style='font-size:.6rem;color:rgba(0,255,255,.38);'>{host_os}</div>"
                        f"<div style='font-size:.58rem;color:rgba(0,255,255,.3);'>🕐 {ts}</div></div>"
                        f"<div style='display:flex;gap:.9rem;flex-wrap:wrap;'>"
                        f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.4rem;color:{sc};font-weight:700;'>{score}%</div><div style='font-size:.5rem;color:rgba(0,255,255,.35);letter-spacing:2px;'>SCORE</div></div>"
                        f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.4rem;color:#ff3333;font-weight:700;'>{crit}</div><div style='font-size:.5rem;color:rgba(0,255,255,.35);letter-spacing:2px;'>CRIT</div></div>"
                        f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.4rem;color:#ff8800;font-weight:700;'>{high}</div><div style='font-size:.5rem;color:rgba(0,255,255,.35);letter-spacing:2px;'>HIGH</div></div>"
                        f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.4rem;color:#ffcc00;font-weight:700;'>{med}</div><div style='font-size:.5rem;color:rgba(0,255,255,.35);letter-spacing:2px;'>MED</div></div>"
                        f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.4rem;color:#00ff88;font-weight:700;'>{enc}/{tot}</div><div style='font-size:.5rem;color:rgba(0,255,255,.35);letter-spacing:2px;'>SECURE</div></div>"
                        f"</div></div>",
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        "<div style='padding:.8rem 1rem;border:1px dashed rgba(0,255,255,.15);"
                        "border-radius:8px;text-align:center;margin-bottom:.7rem;'>"
                        "<span style='font-family:\"Share Tech Mono\",monospace;font-size:.75rem;"
                        "color:rgba(0,255,255,.4);'>⚪ No scan data — click SCAN to analyse this machine</span>"
                        "</div>",
                        unsafe_allow_html=True
                    )

                # ── Action buttons — clean horizontal strip ──
                st.markdown('<div class="shdr" style="margin-top:.2rem;">ACTIONS</div>', unsafe_allow_html=True)
                ab1, ab2, ab3 = st.columns(3)
                with ab1:
                    if st.button("🔍 SCAN NOW", key=f"net_scan_{hkey}", use_container_width=True):
                        st.markdown("<script>document.body.classList.add('scanning');</script>", unsafe_allow_html=True)
                        with st.spinner(f"Scanning {host}…"):
                            ok, data, out, err = run_remote_scan(host)
                        st.markdown("<script>document.body.classList.remove('scanning');</script>", unsafe_allow_html=True)
                        if ok and data:
                            st.session_state.network_results[host] = data
                            st.session_state.network_logs[host] = {"scan_out": out[-2000:], "scan_err": ""}
                            st.success(f"✅ {host}: scan complete.")
                        else:
                            st.session_state.network_logs[host] = {"scan_out": out[-2000:], "scan_err": (err or "unknown error")[-2000:]}
                            st.error(f"❌ {host}: scan failed.")
                        st.rerun()
                with ab2:
                    st.markdown('<div class="btn-en">', unsafe_allow_html=True)
                    if st.button("⚡ AUTO-FIX ALL", key=f"net_applyall_{hkey}", use_container_width=True):
                        with st.spinner(f"Applying all recommended fixes on {host}…"):
                            ok, out, err = run_remote_fix(host, "-ApplyAll")
                        if ok:
                            st.success(f"✅ Fixes applied — rescanning {host}…")
                            s_ok, data, s_out, s_err = run_remote_scan(host)
                            if s_ok and data:
                                st.session_state.network_results[host] = data
                        else:
                            st.session_state.network_logs[host] = {"fix_err": (err or "unknown")[-2000:]}
                            st.error(f"❌ Fix failed on {host}.")
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
                with ab3:
                    if res:
                        # Download report button
                        host_name = res.get('hostname', host)
                        st.download_button(
                            "📄 DOWNLOAD REPORT",
                            data=json.dumps(res, indent=2, default=str),
                            file_name=f"winsec_{host_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json",
                            use_container_width=True,
                            key=f"net_dl_{hkey}"
                        )
                    else:
                        st.button("📄 REPORT (scan first)", key=f"net_dl_dis_{hkey}", use_container_width=True, disabled=True)

                # ── Security controls (only shown if scan data exists) ──
                if res:
                    checks = res.get('checks', {})
                    # Actionable controls only
                    actionable = [(k,l,ep,dp,w) for k,l,ep,dp,w in ALL_CHECKS if ep or dp]
                    seen_ac = set()
                    ctrl_rows = []
                    for k,l,ep,dp,w in actionable:
                        if k not in seen_ac:
                            seen_ac.add(k)
                            ctrl_rows.append((k,l,ep,dp,w))

                    st.markdown('<div class="shdr">SECURITY CONTROLS</div>', unsafe_allow_html=True)
                    for chk_key, chk_label, en_param, dis_param, chk_warn in ctrl_rows:
                        d   = (checks.get(chk_key) or {})
                        rec = str(d.get('recommendation') or 'Not reported by scanner')
                        b   = badge(d.get('status',''), d.get('risk',''), has_data=bool(d))

                        col_info, col_en, col_dis = st.columns([5, 1.4, 1.4])
                        with col_info:
                            st.markdown(
                                f'<div class="frow" style="margin-bottom:0;">'
                                f'<div class="flabel">{chk_label} &nbsp; {b}</div>'
                                f'<div class="fdesc">{_html.escape(rec[:130])}</div>'
                                f'</div>', unsafe_allow_html=True
                            )
                        with col_en:
                            st.markdown("<div style='height:.55rem;'></div>", unsafe_allow_html=True)
                            if en_param:
                                st.markdown('<div class="btn-en">', unsafe_allow_html=True)
                                if st.button("✅ ENABLE", key=f"net_en_{hkey}_{chk_key}_{en_param}", use_container_width=True):
                                    with st.spinner(f"Enabling {chk_label} on {host}…"):
                                        ok, out, err = run_remote_fix(host, en_param)
                                    if ok:
                                        s_ok, data, s_out, s_err = run_remote_scan(host)
                                        if s_ok and data: st.session_state.network_results[host] = data
                                        new_d = (data or {}).get('checks', {}).get(chk_key, {}) if s_ok and data else {}
                                        new_stat = new_d.get('status', '—').upper()
                                        st.markdown(
                                            f"<div style='padding:.5rem .7rem;border-left:3px solid #00ff88;"
                                            f"background:rgba(0,255,136,.06);border-radius:0 6px 6px 0;"
                                            f"font-family:\"Share Tech Mono\",monospace;font-size:.72rem;color:#00ff88;'>"
                                            f"✅ {chk_label} ENABLED · Status: {new_stat}</div>",
                                            unsafe_allow_html=True
                                        )
                                    else:
                                        st.markdown(
                                            f"<div style='padding:.5rem .7rem;border-left:3px solid #ff4444;"
                                            f"background:rgba(255,50,50,.06);border-radius:0 6px 6px 0;"
                                            f"font-family:\"Share Tech Mono\",monospace;font-size:.72rem;color:#ff4444;'>"
                                            f"❌ FAILED — {_html.escape((err or out or '')[:120])}</div>",
                                            unsafe_allow_html=True
                                        )
                                    st.rerun()
                                st.markdown('</div>', unsafe_allow_html=True)
                            else:
                                st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)
                        with col_dis:
                            st.markdown("<div style='height:.55rem;'></div>", unsafe_allow_html=True)
                            if dis_param:
                                st.markdown('<div class="btn-dis">', unsafe_allow_html=True)
                                if st.button("🚫 DISABLE", key=f"net_dis_{hkey}_{chk_key}_{dis_param}", use_container_width=True):
                                    if chk_warn: st.warning(chk_warn)
                                    with st.spinner(f"Disabling {chk_label} on {host}…"):
                                        ok, out, err = run_remote_fix(host, dis_param)
                                    if ok:
                                        s_ok, data, s_out, s_err = run_remote_scan(host)
                                        if s_ok and data: st.session_state.network_results[host] = data
                                        new_d = (data or {}).get('checks', {}).get(chk_key, {}) if s_ok and data else {}
                                        new_stat = new_d.get('status', '—').upper()
                                        st.markdown(
                                            f"<div style='padding:.5rem .7rem;border-left:3px solid #ffaa00;"
                                            f"background:rgba(255,170,0,.06);border-radius:0 6px 6px 0;"
                                            f"font-family:\"Share Tech Mono\",monospace;font-size:.72rem;color:#ffaa00;'>"
                                            f"⚠️ {chk_label} DISABLED · Status: {new_stat}</div>",
                                            unsafe_allow_html=True
                                        )
                                    else:
                                        st.markdown(
                                            f"<div style='padding:.5rem .7rem;border-left:3px solid #ff4444;"
                                            f"background:rgba(255,50,50,.06);border-radius:0 6px 6px 0;"
                                            f"font-family:\"Share Tech Mono\",monospace;font-size:.72rem;color:#ff4444;'>"
                                            f"❌ FAILED — {_html.escape((err or out or '')[:120])}</div>",
                                            unsafe_allow_html=True
                                        )
                                    st.rerun()
                                st.markdown('</div>', unsafe_allow_html=True)
                            else:
                                st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)
                        st.markdown("<div style='height:.15rem;'></div>", unsafe_allow_html=True)

                    # Monitor-only checks in 2 cols
                    monitor_only = [(k,l) for k,l,ep,dp,_ in ALL_CHECKS if not ep and not dp]
                    seen_mo = set()
                    mo_rows = [(k,l) for k,l in monitor_only if k not in seen_mo and not seen_mo.add(k)]
                    if mo_rows:
                        st.markdown('<div class="shdr">MONITOR STATUS</div>', unsafe_allow_html=True)
                        ml, mr = st.columns(2)
                        for i,(k,l) in enumerate(mo_rows):
                            with ml if i%2==0 else mr:
                                check_row(k, l, results=res)

                # Error log
                if logs.get("scan_err") or logs.get("fix_err"):
                    with st.expander("⚠️ Error Log", expanded=False):
                        if logs.get("scan_err"):
                            st.code(logs["scan_err"], language="text")
                        if logs.get("fix_err"):
                            st.code(logs["fix_err"], language="text")

elif page == "📊 REPORTS":
    st.markdown("<h2>📊 FLEET SECURITY REPORT</h2>", unsafe_allow_html=True)
    st.markdown(
        "<div style='font-family:\"Share Tech Mono\",monospace;font-size:.7rem;"
        "color:rgba(0,255,255,.45);letter-spacing:2px;margin-bottom:1rem;'>"
        "CONSOLIDATED REPORT — ALL SCANNED MACHINES (THIS PC + LAN NETWORK)</div>",
        unsafe_allow_html=True
    )

    # ── Collect all machines ──
    all_machines = []

    # Main PC
    sr_main = st.session_state.get('scan_results')
    if sr_main:
        all_machines.append({
            "label": "🖥️ THIS PC",
            "data":  sr_main,
            "is_main": True
        })

    # LAN machines
    for host in st.session_state.get('network_hosts', []):
        res = st.session_state.network_results.get(host) or load_network_result(host)
        if res:
            all_machines.append({
                "label": f"🌐 {host}",
                "data":  res,
                "is_main": False
            })

    if not all_machines:
        st.markdown(
            "<div style='text-align:center;padding:3rem;border:1px dashed rgba(0,255,255,.2);"
            "border-radius:12px;margin-top:2rem;'>"
            "<div style='font-size:3rem;'>📡</div>"
            "<div style='font-family:\"Share Tech Mono\",monospace;color:rgba(0,255,255,.6);"
            "font-size:1rem;margin-top:1rem;letter-spacing:3px;'>NO MACHINES SCANNED YET</div>"
            "<div style='color:rgba(180,210,240,.5);font-size:.8rem;margin-top:.5rem;'>"
            "Run a local scan from Security Scan, or add LAN hosts and scan them in LAN NETWORK.</div>"
            "</div>",
            unsafe_allow_html=True
        )
    else:
        # ── Fleet summary bar chart ──
        if len(all_machines) > 1:
            st.markdown('<div class="shdr">FLEET OVERVIEW</div>', unsafe_allow_html=True)
            fleet_names  = [m['label'] for m in all_machines]
            fleet_scores = [m['data'].get('summary', {}).get('security_score', 0) for m in all_machines]
            fleet_crits  = [m['data'].get('summary', {}).get('critical_risks', 0) for m in all_machines]
            fleet_high   = [m['data'].get('summary', {}).get('high_risks', 0) for m in all_machines]
            bar_colors   = ['#00ff88' if s >= 80 else '#ffaa00' if s >= 60 else '#ff4444' for s in fleet_scores]

            col_fleet1, col_fleet2 = st.columns(2)
            with col_fleet1:
                fig_fleet = go.Figure()
                fig_fleet.add_trace(go.Bar(
                    name='Security Score', x=fleet_names, y=fleet_scores,
                    marker=dict(color=bar_colors, line=dict(color='rgba(0,255,255,.3)', width=1)),
                    text=[f"{s}%" for s in fleet_scores], textposition='outside',
                    textfont=dict(color='#00ffff', family='Share Tech Mono', size=10)
                ))
                fig_fleet.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#00ffff', family='Share Tech Mono', size=10),
                    title=dict(text='SECURITY SCORES', font=dict(size=11, color='#00ffff')),
                    height=240, margin=dict(t=35,b=10,l=10,r=10),
                    yaxis=dict(range=[0,115], showgrid=False, color='#00ffff'),
                    xaxis=dict(showgrid=False, color='#00ffcc'),
                    showlegend=False
                )
                st.plotly_chart(fig_fleet, use_container_width=True)

            with col_fleet2:
                fig_risk = go.Figure()
                fig_risk.add_trace(go.Bar(
                    name='Critical', x=fleet_names, y=fleet_crits,
                    marker_color='#ff3333', text=fleet_crits, textposition='outside',
                    textfont=dict(color='#ff3333', family='Share Tech Mono', size=10)
                ))
                fig_risk.add_trace(go.Bar(
                    name='High', x=fleet_names, y=fleet_high,
                    marker_color='#ff8800', text=fleet_high, textposition='outside',
                    textfont=dict(color='#ff8800', family='Share Tech Mono', size=10)
                ))
                fig_risk.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#00ffff', family='Share Tech Mono', size=10),
                    title=dict(text='CRITICAL & HIGH RISKS', font=dict(size=11, color='#00ffff')),
                    height=240, margin=dict(t=35,b=10,l=10,r=10), barmode='group',
                    yaxis=dict(showgrid=False, color='#00ffff'),
                    xaxis=dict(showgrid=False, color='#00ffcc'),
                    legend=dict(font=dict(color='#00ffcc', size=9),
                                bgcolor='rgba(0,0,0,0)', bordercolor='rgba(0,255,255,.1)')
                )
                st.plotly_chart(fig_risk, use_container_width=True)

            # Summary table
            st.markdown('<div class="shdr">FLEET SUMMARY TABLE</div>', unsafe_allow_html=True)
            table_rows = []
            for m in all_machines:
                s    = m['data'].get('summary', {})
                sc_v = s.get('security_score', 0)
                g    = "A" if sc_v >= 90 else "B" if sc_v >= 80 else "C" if sc_v >= 60 else "D" if sc_v >= 40 else "F"
                table_rows.append({
                    "Machine":  m['label'],
                    "Grade":    g,
                    "Score":    f"{sc_v}%",
                    "Critical": int(s.get('critical_risks', 0)),
                    "High":     int(s.get('high_risks', 0)),
                    "Medium":   int(s.get('medium_risks', 0)),
                    "Secure":   f"{s.get('enabled_checks',0)}/{s.get('total_checks',0)}",
                    "Last Scan":m['data'].get('timestamp', 'N/A'),
                    "OS":       m['data'].get('os_version', 'N/A')[:30],
                })
            st.dataframe(table_rows, use_container_width=True, hide_index=True)
            st.markdown("---")

        # ── Per-machine detail ──
        st.markdown('<div class="shdr">PER-MACHINE DETAILED REPORTS</div>', unsafe_allow_html=True)

        for m in all_machines:
            mdata  = m['data']
            summ   = mdata.get('summary', {})
            score  = summ.get('security_score', 0)
            crit   = summ.get('critical_risks', 0)
            high   = summ.get('high_risks', 0)
            med    = summ.get('medium_risks', 0)
            enc    = summ.get('enabled_checks', 0)
            tot    = summ.get('total_checks', 0)
            sc     = "#00ff88" if score >= 80 else "#ffaa00" if score >= 60 else "#ff4444"
            checks = mdata.get('checks', {})
            ts     = mdata.get('timestamp', 'N/A')
            host   = mdata.get('hostname', m['label'])
            os_ver = mdata.get('os_version', 'Unknown')
            grade  = "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 60 else "D" if score >= 40 else "F"
            gc     = "#00ff88" if grade in ("A","B") else "#ffaa00" if grade == "C" else "#ff4444"

            with st.expander(f"{m['label']} — Score: {score}%  |  Critical: {crit}  |  Grade: {grade}", expanded=m['is_main']):
                # Header card
                st.markdown(
                    f"<div style='display:flex;gap:1.2rem;padding:1rem;margin-bottom:.8rem;"
                    f"background:linear-gradient(135deg,rgba(0,20,80,.18),rgba(0,255,255,.03));"
                    f"border:1px solid rgba(0,255,255,.15);border-radius:10px;flex-wrap:wrap;align-items:center;'>"
                    f"<div style='text-align:center;min-width:65px;'>"
                    f"<div style='font-family:\"Orbitron\",monospace;font-size:2.8rem;font-weight:700;"
                    f"color:{gc};line-height:1;'>{grade}</div>"
                    f"<div style='font-size:.55rem;color:rgba(0,255,255,.45);letter-spacing:2px;'>GRADE</div></div>"
                    f"<div style='flex:1;min-width:160px;'>"
                    f"<div style='font-family:\"Share Tech Mono\",monospace;font-size:.9rem;color:#00ffff;'>"
                    f"🖥️ {host}</div>"
                    f"<div style='font-size:.65rem;color:rgba(0,255,255,.4);margin-top:.2rem;'>OS: {os_ver[:45]}</div>"
                    f"<div style='font-size:.65rem;color:rgba(0,255,255,.4);'>SCAN: {ts}</div></div>"
                    f"<div style='display:flex;gap:1rem;flex-wrap:wrap;'>"
                    f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.6rem;color:{sc};font-weight:700;'>{score}%</div><div style='font-size:.55rem;color:rgba(0,255,255,.4);'>SCORE</div></div>"
                    f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.6rem;color:#ff3333;font-weight:700;'>{crit}</div><div style='font-size:.55rem;color:rgba(0,255,255,.4);'>CRITICAL</div></div>"
                    f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.6rem;color:#ff8800;font-weight:700;'>{high}</div><div style='font-size:.55rem;color:rgba(0,255,255,.4);'>HIGH</div></div>"
                    f"<div style='text-align:center;'><div style='font-family:\"Share Tech Mono\",monospace;font-size:1.6rem;color:#00ff88;font-weight:700;'>{enc}/{tot}</div><div style='font-size:.55rem;color:rgba(0,255,255,.4);'>SECURE</div></div>"
                    f"</div></div>",
                    unsafe_allow_html=True
                )

                # Charts
                c_pie, c_radar = st.columns(2)
                with c_pie:
                    lp  = ['Secure','High','Medium','Critical']
                    vp  = [enc, high, med, crit]
                    cp  = ['#00ff88','#ff8800','#ffcc00','#ff3333']
                    lv2 = [(l,v,c) for l,v,c in zip(lp,vp,cp) if v > 0] or [('No Data',1,'#444')]
                    lf2,vf2,cf2 = zip(*lv2)
                    fp  = go.Figure(go.Pie(
                        labels=lf2, values=vf2, hole=.52,
                        marker=dict(colors=list(cf2), line=dict(color='rgba(0,0,0,.3)',width=2)),
                        textinfo='label+percent',
                        textfont=dict(family='Share Tech Mono',size=8,color='#00ffff'),
                    ))
                    fp.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', showlegend=False,
                        title=dict(text='COMPLIANCE', font=dict(size=10,color='#00ffff',family='Share Tech Mono')),
                        height=190, margin=dict(t=28,b=5,l=5,r=5),
                        annotations=[dict(text=f'{score}%',x=.5,y=.5,showarrow=False,
                                          font=dict(size=16,color=sc,family='Share Tech Mono'))]
                    )
                    st.plotly_chart(fp, use_container_width=True)

                with c_radar:
                    cats_r = ['Firewall','Defender','RDP','UAC','Updates','BitLocker','USB']
                    keys_r = ['firewall','defender','rdp','uac','updates','bitlocker','usb_policy']
                    rm     = {'low':1,'info':1,'medium':2,'high':3,'critical':4}
                    vr     = [rm.get((checks.get(k) or {}).get('risk',''),0) for k in keys_r]
                    vr.append(vr[0]); cr = cats_r+[cats_r[0]]
                    fr = go.Figure(go.Scatterpolar(
                        r=vr, theta=cr, fill='toself',
                        fillcolor='rgba(0,255,255,.06)',
                        line=dict(color='rgba(0,255,255,.55)',width=1.5),
                        marker=dict(color='#00ffff',size=4),
                    ))
                    fr.update_layout(
                        polar=dict(
                            bgcolor='rgba(0,0,0,0)',
                            radialaxis=dict(visible=True,range=[0,4],
                                           tickfont=dict(size=6,color='rgba(0,255,255,.35)'),
                                           gridcolor='rgba(0,255,255,.07)',linecolor='rgba(0,255,255,.1)'),
                            angularaxis=dict(tickfont=dict(size=7,color='#00ffcc'),
                                            gridcolor='rgba(0,255,255,.08)',linecolor='rgba(0,255,255,.12)'),
                        ),
                        paper_bgcolor='rgba(0,0,0,0)',
                        title=dict(text='RISK RADAR',font=dict(size=10,color='#00ffff',family='Share Tech Mono')),
                        height=190, margin=dict(t=30,b=5,l=20,r=20), showlegend=False
                    )
                    st.plotly_chart(fr, use_container_width=True)

                # Check rows
                st.markdown('<div class="shdr" style="margin-top:.2rem;">CHECK RESULTS</div>', unsafe_allow_html=True)
                cl, cr2 = st.columns(2)
                seen_r = set()
                uc = [(k,lbl) for k,lbl,*_ in ALL_CHECKS if k not in seen_r and not seen_r.add(k)]
                mid2 = (len(uc)+1)//2
                for i,(k,lbl) in enumerate(uc):
                    with cl if i < mid2 else cr2:
                        check_row(k, lbl, results=mdata)

                # Per-machine download
                html_rows2 = ""
                seen3 = set()
                for k, lbl2, *_ in ALL_CHECKS:
                    if k in seen3: continue
                    seen3.add(k)
                    dv = (checks.get(k) or {})
                    st2 = dv.get('status','—'); rk2 = dv.get('risk','—')
                    re2 = dv.get('recommendation','—')
                    rc2 = '#00cc66' if rk2=='low' else '#ff8800' if rk2 in ('medium','high') else '#ff3333' if rk2=='critical' else '#888'
                    html_rows2 += f"<tr><td>{lbl2}</td><td style='color:{rc2};font-weight:bold;'>{st2.upper()}</td><td style='color:{rc2};'>{rk2.upper()}</td><td>{re2}</td></tr>"
                html_rpt = f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<title>WinSec Report — {host}</title>
<style>body{{background:#05050f;color:#c0d8e8;font-family:'Courier New',monospace;padding:2rem;}}
h1{{color:#00ffff;letter-spacing:3px;}}h2{{color:#00ffcc;font-size:.95rem;letter-spacing:2px;}}
table{{width:100%;border-collapse:collapse;margin-top:1rem;}}
th{{background:rgba(0,255,255,.08);color:#00ffff;padding:.45rem .6rem;text-align:left;border:1px solid rgba(0,255,255,.15);font-size:.75rem;letter-spacing:2px;}}
td{{padding:.4rem .6rem;border:1px solid rgba(0,255,255,.08);font-size:.75rem;}}
tr:hover{{background:rgba(0,255,255,.03);}}.score{{font-size:1.8rem;color:{sc};font-weight:bold;}}
</style></head><body>
<h1>🛡️ WINSEC-AGENT SECURITY REPORT</h1>
<h2>HOST: {host} &nbsp;|&nbsp; OS: {os_ver} &nbsp;|&nbsp; SCAN: {ts}</h2>
<p>Score: <span class='score'>{score}%</span> &nbsp; Grade: <b style='color:{gc};font-size:1.4rem;'>{grade}</b>
&nbsp; Critical: <b style='color:#ff3333;'>{crit}</b> &nbsp; High: <b style='color:#ff8800;'>{high}</b>
&nbsp; Secure: <b style='color:#00ff88;'>{enc}/{tot}</b></p>
<table><thead><tr><th>CHECK</th><th>STATUS</th><th>RISK</th><th>RECOMMENDATION</th></tr></thead>
<tbody>{html_rows2}</tbody></table>
<p style='color:rgba(0,255,255,.3);font-size:.65rem;margin-top:1.5rem;'>WinSec-Agent Ultimate · Degen Den Labs · {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
</body></html>"""
                dl1, dl2 = st.columns(2)
                with dl1:
                    st.download_button(
                        f"⬇️ JSON — {host}",
                        data=json.dumps(mdata, indent=2, default=str),
                        file_name=f"winsec_{host}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json", use_container_width=True,
                        key=f"dl_json_{host}"
                    )
                with dl2:
                    st.download_button(
                        f"📄 HTML — {host}",
                        data=html_rpt,
                        file_name=f"winsec_{host}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
                        mime="text/html", use_container_width=True,
                        key=f"dl_html_{host}"
                    )


# ─── FOOTER ───────────────────────────────────────────────────────────────────
st.markdown(
    '<div class="footer">🛡️ WINSEC-AGENT ULTIMATE &nbsp;|&nbsp; '
    '© DEGEN DEN LABS — CYBERSECURITY AUTOMATION DIVISION</div>',
    unsafe_allow_html=True
)
