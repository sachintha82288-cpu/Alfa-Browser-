START_PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Alfa Start</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    font-family: -apple-system, "Segoe UI", Roboto, Ubuntu, sans-serif;
    background: linear-gradient(160deg, #0f1220 0%, #1b2140 55%, #24305e 100%);
    color: #e8eaf6;
  }
  h1 { font-size: 3rem; margin: 0 0 .3em; letter-spacing: .02em; }
  h1 span { color: #7c9cff; }
  p.tag { margin: 0 0 2em; color: #9aa3c7; }
  form { width: min(560px, 88vw); display: flex; }
  input[type=text] {
    flex: 1; padding: 14px 18px; font-size: 1rem; color: #e8eaf6;
    background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.18);
    border-radius: 10px 0 0 10px; outline: none;
  }
  input[type=text]:focus { border-color: #7c9cff; }
  button {
    padding: 14px 22px; font-size: 1rem; cursor: pointer; color: #fff;
    background: #4056c7; border: none; border-radius: 0 10px 10px 0;
  }
  button:hover { background: #5468d8; }
  .links { margin-top: 2.4em; display: flex; gap: 1.1em; flex-wrap: wrap; justify-content: center; }
  .links a {
    color: #b9c3ec; text-decoration: none; padding: 8px 16px;
    background: rgba(255,255,255,.06); border-radius: 8px; font-size: .95rem;
  }
  .links a:hover { background: rgba(255,255,255,.14); color: #fff; }
</style>
</head>
<body>
  <h1>Alfa<span>Browser</span></h1>
  <p class="tag">Fast. Focused. Debug everything.</p>
  <form onsubmit="event.preventDefault(); window.location = 'https://duckduckgo.com/?q=' + encodeURIComponent(document.getElementById('q').value);">
    <input id="q" type="text" placeholder="Search the web or type a URL" autofocus>
    <button type="submit">Go</button>
  </form>
  <div class="links">
    <a href="https://duckduckgo.com">DuckDuckGo</a>
    <a href="https://wikipedia.org">Wikipedia</a>
    <a href="https://github.com">GitHub</a>
    <a href="https://developer.mozilla.org">MDN</a>
    <a href="https://news.ycombinator.com">Hacker News</a>
  </div>
</body>
</html>
"""
