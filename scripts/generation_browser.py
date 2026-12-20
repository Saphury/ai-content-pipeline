"""Browser half of scripts.accept_generation, using the existing Playwright runtime."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def exercise(page, base, source, stage):
    if stage == "submit":
        for mode, width in [("image", 1280), ("video", 390)]:
            page.set_viewport_size(dict(width=width, height=840))
            page.goto(f"{base}/create/{mode}/?model=1&source={source}")
            assert page.locator("[name=references]").first.is_checked()
            page.fill("#id_instructions", "Warm sunset")
            page.locator("[value=assist]").click()
            page.locator("#use-suggestion").click()
            assert page.locator("#id_prompt").input_value()
            page.fill("#id_prompt", "Original review")
            if mode == "video":
                page.select_option("#id_resolution", "480P")
                page.fill("#id_duration", "2")
            else:
                page.select_option("#id_candidates", "2")
            page.get_by_text("Review draft", exact=True).click()
            page.locator("[value=generate]").wait_for()
            page.fill("#id_prompt", "Updated review " + mode)
            assert not page.locator("[value=generate]").is_visible()
            page.get_by_text("Review draft", exact=True).click()
            page.locator("[value=generate]").click()
            page.get_by_text("Generation queued", exact=True).wait_for()
        return

    page.goto(base + "/create/history/")
    assert page.locator("article").count() == 3
    page.locator("article video").first.evaluate("async v=>{v.muted=true;await v.play()}")
    page.locator("article img").first.evaluate("i=>i.decode()")
    for index, value in [(0, "approved"), (1, "rejected"), (1, "pending"), (2, "approved")]:
        article = page.locator("article").nth(index)
        with page.expect_navigation() as nav:
            article.locator(f"[value={value}]").click()
        assert nav.value.status == 200
        assert value.title() in article.inner_text()
    page.select_option("[name=status]", "approved")
    page.get_by_text("Filter", exact=True).click()
    assert page.locator("article").count() == 2


if __name__ == "__main__":
    base, source, stage = sys.argv[1:]
    assert urlsplit(base).hostname == "127.0.0.1"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page()
        page.context.add_cookies([dict(name="__Host-pipeline", value=sys.stdin.read().strip(),
                                       url="https://127.0.0.1/", secure=True)])
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        exercise(page, base, source, stage)
        assert not errors, errors
