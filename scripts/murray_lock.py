#!/usr/bin/python3
"""版权期内书卷加密上站：_site/<书>/**/index.html → <书>-lock/**/index.html

慕理《罗马书注释》（Eerdmans 1959/1965）用户 2026-12-15 定：上站，但要访问码；
杨《以赛亚书注释》三卷（Eerdmans 1965–1972）、罗伯森《诗篇的脉络》（P&R 2015）12-16 同样上站；亨德里克森《马太福音注释》（Baker 1973）12-17 同样上站。**所有版权期内的书共用一个访问码与盐**，
localStorage 键名也共用（沿用最早的 murray-lock-key）：读者输过一次，各书都免输。
- 明文只在本地：murray/、young/、robertson/（md）、*_raw/、各书 layout 照旧 gitignore；
- 仓库里只有密文壳页：整页 HTML 用 AES-256-GCM 加密，密钥 = PBKDF2-SHA256(访问码, 全书共用盐, ITER)；
  浏览器输码后派生密钥、解密、document.write 整页；密钥存 localStorage，同一浏览器之后各页免输；
- 访问码只在 murray_raw/lock_code.txt（gitignore），不进仓库、不进本脚本；
- 壳页是无 front matter 的静态文件：不进 search.json / 首页列表；另加 noindex。

用法：先让本地 jekyll（serve 或 build）把 murray/、young/ 渲染进 _site，再
    /usr/bin/python3 scripts/murray_lock.py            # 全部书卷
    /usr/bin/python3 scripts/murray_lock.py young      # 只出一本（每次重出密文都会变，别动没改的书）
_site 有页面比 md 底本旧就 ⛔ 不出。
"""
import base64, html, json, os, re, secrets, sys, hashlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SITE = Path(__file__).resolve().parent.parent
# 书卷：(键, 明文目录, 壳页标题, 明文残留自检正则)
BOOKS = [('murray', 'murray/romans', '慕理罗马书注释', r'Paul|保罗|罗马书第'),
         ('young', 'young/isaiah', '杨以赛亚书注释', r'Isaiah|Hezekiah|Sennacherib|prophet'),
         ('robertson', 'robertson/psalms', '罗伯森《诗篇的脉络》', r'Psalter|Messiah|弥赛亚|大卫'),
         ('hendriksen', 'hendriksen/matthew', '亨德里克森马太福音注释', r'Jesus|Pharisee|耶稣|法利赛'),
         # 杨《但以理书注释》（Eerdmans 1949）：2026-12-19 用户定同法上站，壳页在 young-lock/daniel/
         ('young-daniel', 'young/daniel', '杨但以理书注释', r'Daniel|Nebuchadnezzar|Babylon|prophecy'),
         # 杜吉德《以西结书》（NIVAC, Zondervan 1999）：2026-12-19 用户定同法上站，壳页在 duguid-lock/ezekiel/
         ('duguid', 'duguid/ezekiel', '杜吉德以西结书注释', r'Ezekiel|exile|Jerusalem|Israel')]
CODE = SITE / 'murray_raw' / 'lock_code.txt'
SALT_F = SITE / 'murray_raw' / 'lock_salt.txt'   # 盐固定下来：重出时密钥不变，读者 localStorage 里的密钥继续有效
ITER = 600_000
ORIGIN = 'https://whcjb.github.io'


def page_of(md, MD, SRC):
    """md 底本 → _site 里的 index.html（index.html 本身对应目录首页）。"""
    rel = md.relative_to(MD)
    if rel.name == 'index.html':
        return SRC / rel.parent / 'index.html'
    return SRC / rel.parent / rel.stem / 'index.html'


SHELL = '''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<title>__TITLE__ · 需访问码</title>
<meta property="og:title" content="__TITLE__">
<meta property="og:image" content="https://whcjb.github.io/img/share-thumb.jpg">
<link rel="apple-touch-icon" sizes="180x180" href="/img/apple-touch-icon.png">
<style>
:root{--bg:#fdfcf8;--fg:#2b2f36;--mute:#8a8f99;--line:#d9d4c7;--acc:#34495e}
@media (prefers-color-scheme:dark){:root{--bg:#1d1f23;--fg:#e4e1d8;--mute:#9a9ea6;--line:#3a3d44;--acc:#8fa9c4}}
html,body{margin:0;background:var(--bg);color:var(--fg);font-family:"Songti SC","Noto Serif SC",serif}
.box{max-width:340px;margin:18vh auto 0;padding:0 16px;text-align:center}
h1{font-size:1.25em;font-weight:normal;letter-spacing:.15em;margin:0 0 .3em}
p{color:var(--mute);font-size:.9em;margin:0 0 1.6em}
input{width:100%;box-sizing:border-box;font-size:1.1em;padding:.55em .7em;border:1px solid var(--line);border-radius:6px;
 background:transparent;color:var(--fg);text-align:center;letter-spacing:.3em}
button{margin-top:.9em;width:100%;font-size:1em;padding:.55em;border:0;border-radius:6px;background:var(--acc);color:#fff;cursor:pointer}
button:disabled{opacity:.6}
.err{color:#b4443c;min-height:1.4em;margin-top:.8em;font-size:.9em}
</style></head><body>
<div class="box">
<h1>__TITLE__</h1>
<p>请输入访问码</p>
<form id="f"><input id="c" type="password" inputmode="numeric" autocomplete="current-password" placeholder="访问码" autofocus>
<button id="b" type="submit">进入</button></form>
<div class="err" id="e"></div>
</div>
<script>
(function(){
var D=__DATA__, K="murray-lock-key";
function u8(s){var b=atob(s),a=new Uint8Array(b.length);for(var i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return a}
function b64(a){var s="";for(var i=0;i<a.length;i++)s+=String.fromCharCode(a[i]);return btoa(s)}
async function open(raw){
  var key=await crypto.subtle.importKey("raw",raw,"AES-GCM",false,["decrypt"]);
  var pt=await crypto.subtle.decrypt({name:"AES-GCM",iv:u8(D.iv)},key,u8(D.ct));
  var h=new TextDecoder().decode(pt);
  // 壳页还没解析完就 document.write，会把正文接在壳页后面而不是换掉整页：等 load 之后再换
  if(document.readyState!=="complete")await new Promise(function(r){addEventListener("load",r,{once:true})});
  document.open();document.write(h);document.close();
  if(location.hash){var t=location.hash;setTimeout(function(){location.hash="";location.hash=t},0)}
}
async function derive(code){
  var base=await crypto.subtle.importKey("raw",new TextEncoder().encode(code),"PBKDF2",false,["deriveBits"]);
  var bits=await crypto.subtle.deriveBits({name:"PBKDF2",salt:u8(D.salt),iterations:D.iter,hash:"SHA-256"},base,256);
  return new Uint8Array(bits);
}
var saved=null;try{saved=localStorage.getItem(K)}catch(_){}
if(saved){document.documentElement.style.visibility="hidden";   // 已存密钥：不闪输码框
  open(u8(saved)).catch(function(){try{localStorage.removeItem(K)}catch(_){}document.documentElement.style.visibility=""})}
document.getElementById("f").addEventListener("submit",async function(ev){
  ev.preventDefault();var b=document.getElementById("b"),e=document.getElementById("e");
  b.disabled=true;e.textContent="";b.textContent="验证中…";
  try{var raw=await derive(document.getElementById("c").value.trim());
    await open(raw);try{localStorage.setItem(K,b64(raw))}catch(_){}}
  catch(_){e.textContent="访问码不对";b.disabled=false;b.textContent="进入"}
});
})();
</script></body></html>
'''


def lock(key, aes, salt, rel, title, leak_re):
    MD, SRC = SITE / rel, SITE / '_site' / rel
    top = rel.split('/')[0]
    DEST = SITE / f'{top}-lock' / rel.split('/', 1)[1]
    mds = sorted(MD.rglob('*.md')) + sorted(MD.rglob('index.html'))
    stale = [m for m in mds if not page_of(m, MD, SRC).exists() or page_of(m, MD, SRC).stat().st_mtime < m.stat().st_mtime]
    if stale:
        sys.exit('⛔ _site 未渲染或比底本旧（先让本地 jekyll 重建）：\n  ' +
                 '\n  '.join(str(m.relative_to(SITE)) for m in stale[:10]))
    n = 0
    for m in mds:
        h = page_of(m, MD, SRC).read_text()
        h = re.sub(r'https?://(localhost|127\.0\.0\.1):\d+', ORIGIN, h)
        h = h.replace(f'/{top}/', f'/{top}-lock/')
        # 12-18 用户令：本地页不显示「本地阅读 · 不上站」，上站版也不再加「🔒 凭访问码阅读」
        if '本地阅读' in h or '凭访问码阅读' in h:
            sys.exit(f'⛔ {m.relative_to(SITE)} 的 _site 渲染页还带旧标签（layout 改过，先让本地 jekyll 重建）')
        if re.search(rf'["\'(]/{top}/', h):
            sys.exit(f'⛔ {m.relative_to(SITE)} 仍有指向本地明文 /{top}/ 的链接')
        iv = secrets.token_bytes(12)
        data = {'salt': base64.b64encode(salt).decode(), 'iter': ITER,
                'iv': base64.b64encode(iv).decode(),
                'ct': base64.b64encode(aes.encrypt(iv, h.encode(), None)).decode()}
        out = DEST / page_of(m, MD, SRC).relative_to(SRC)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(SHELL.replace('__TITLE__', title).replace('__DATA__', json.dumps(data)))
        n += 1
    # 明文残留自检：壳页里不该出现正文常见字样
    leak = [p for p in DEST.rglob('index.html')
            if re.search(leak_re, re.sub(r'var D=\{.*?\}, K=', '', p.read_text()))]
    if leak:
        sys.exit(f'⛔ 壳页有明文残留：{leak[:3]}')
    print(f'✓ {title} {n} 页加密 → {DEST.relative_to(SITE)}/（ITER={ITER}）')


def main():
    if not CODE.exists():
        sys.exit(f'⛔ 缺访问码文件 {CODE.relative_to(SITE)}')
    code = CODE.read_text().strip()
    if not SALT_F.exists():
        SALT_F.write_text(base64.b64encode(secrets.token_bytes(16)).decode())
    salt = base64.b64decode(SALT_F.read_text().strip())
    key = hashlib.pbkdf2_hmac('sha256', code.encode(), salt, ITER, 32)
    aes = AESGCM(key)
    want = set(sys.argv[1:])
    for k, rel, title, leak_re in BOOKS:
        if not want or k in want:
            lock(k, aes, salt, rel, title, leak_re)


if __name__ == '__main__':
    main()
