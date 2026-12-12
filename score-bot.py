import re
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

URL = "https://www.cricbuzz.com/"
SCREENSHOT_FILE = "score.png"

SCORE_RE = re.compile(r"\b\d+/\d+(?:\s*\([^)]+\))?|\b\d+\s*\(\d+(?:\.\d+)?\s*ov\)", re.IGNORECASE)
TEAM_OR_STATUS_RE = re.compile(
    r"\b(IND|AUS|ENG|SA|NZ|PAK|SL|BAN|AFG|WI|CSK|MI|RCB|KKR|RR|DC|SRH|LSG|GT|PBKS|vs|need|won by|stumps|lunch|tea|live)\b",
    re.IGNORECASE,
)


def extract_score_lines(page: Page, max_lines: int = 4) -> list[str]:
  raw_text = (page.locator("body").inner_text() or "").strip()
  lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines()]
  lines = [line for line in lines if line and len(line) <= 120]

  matched: list[str] = []
  for i, line in enumerate(lines):
    has_score = bool(SCORE_RE.search(line))
    has_context = bool(TEAM_OR_STATUS_RE.search(line))

    if has_score and has_context:
      candidate = line
    elif has_score and i > 0:
      # Combine team/label line above with score line if split across lines
      candidate = f"{lines[i - 1]} {line}".strip()
    elif has_context and ("vs" in line.lower() or "need" in line.lower() or "won by" in line.lower()):
      candidate = line
    else:
      continue

    if candidate not in matched:
      matched.append(candidate)
    if len(matched) >= max_lines:
      break

  return matched


def capture_score(headless: bool = False) -> None:
  with sync_playwright() as p:
    browser = p.chromium.launch(headless=headless)
    page: Page = browser.new_page(viewport={"width": 1280, "height": 800})

    try:
      page.goto(URL, wait_until="domcontentloaded", timeout=25000)

      body = page.locator("body").first
      body.wait_for(state="visible", timeout=15000)
      page.wait_for_function(
          "() => document.body && document.body.innerText.trim().length > 50",
          timeout=15000,
      )

      score_lines = extract_score_lines(page)
      if not score_lines:
        print("No live match found right now")
        return

      for line in score_lines:
        print(line)

      page.screenshot(path=SCREENSHOT_FILE, full_page=True)
      print(f"\nsaved {SCREENSHOT_FILE}")

    except PlaywrightTimeoutError:
      print("No live match found right now")
    finally:
      browser.close()


if __name__ == "__main__":
  # Run headed first to watch it work, then switch to headless=True
  capture_score(headless=False)