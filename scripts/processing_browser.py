"""Playwright checks for scripts.accept_processing."""
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def exercise(page, base, stage):
    if stage == "queue":
        page.goto(base + "/review/")
        assert page.locator(".candidate-grid article").count() == 2
        page.locator("video").first.evaluate("async v=>{v.muted=true;await v.play()}")
        page.get_by_role("button", name="Move later").first.click()
        assert page.locator(".candidate-grid article").first.locator("video").count() == 1
        page.get_by_text("Approve carousel", exact=True).click()
    page.goto(base + "/library/")
    page.get_by_text("Preview and export →", exact=True).click()
    if stage == "queue":
        page.select_option("#id_ratio", "4:5")
        page.select_option("#id_framing", "crop")
        assert not page.locator("#export-submit").is_visible()
        page.get_by_text("Update preview", exact=True).click()
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for frame in page.locator(".frame-preview").all():
                bounds = frame.bounding_box()
                assert abs(bounds["width"] / bounds["height"] - .8) < .01
        page.locator("#export-submit button").click()
        page.get_by_text("4:5 · Crop · Queued", exact=True).wait_for()
        page.select_option("#id_ratio", "1:1")
        print("queued", flush=True)
        page.get_by_text("4:5 · Crop · Ready", exact=True).wait_for(timeout=30000)
        assert page.input_value("#id_ratio") == "1:1"
        assert not page.locator("#export-submit").is_visible()
    else:
        from zipfile import ZipFile
        with page.expect_download() as event:
            page.get_by_text("Download all in order (ZIP)", exact=True).click()
        with ZipFile(event.value.path()) as collection:
            assert collection.namelist() == ["01.mp4", "02.jpg"]
            assert collection.testzip() is None
        links = page.locator("#exports a[download]:not([href$='/collection/'])")
        assert links.count() == 2
        page.get_by_text("Preview exported copy 1", exact=True).click()
        page.locator("#exports video").evaluate("async v=>{v.muted=true;await v.play();v.pause()}")
        page.get_by_text("Preview exported copy 2", exact=True).click()
        page.locator("#exports img").evaluate("img=>img.decode()")
        for index, suffix in enumerate(("-01.mp4", "-02.jpg")):
            with page.expect_download() as event:
                links.nth(index).click()
            assert event.value.suggested_filename.endswith(suffix)
            assert event.value.path().stat().st_size > 0
        page.get_by_text("Prepare local draft →", exact=True).click()
        assert page.input_value("#id_kind") == "carousel"
        assert page.locator(".candidate-grid article").first.locator("video").count() == 1
        page.fill("#id_caption", "Synthetic ")
        page.locator("#insert-caption").click()
        assert page.input_value("#id_caption") == "Synthetic collection"
        page.fill("#id_caption", "Synthetic collection edited")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.select_option("#id_disclosure", "no")
        page.get_by_text("Save local draft", exact=True).click()
        page.get_by_text("Synthetic collection edited", exact=True).wait_for()
        page.goto(base + "/library/")
        page.get_by_text("Reset", exact=True).click()
        page.get_by_text("No matching jobs.", exact=False).wait_for()


if __name__ == "__main__":
    base, stage = sys.argv[1:]
    assert urlsplit(base).hostname == "127.0.0.1"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page()
        page.context.add_cookies([dict(name="__Host-pipeline", value=sys.stdin.read().strip(),
                                       url="https://127.0.0.1/", secure=True)])
        page.set_default_timeout(7500)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        exercise(page, base, stage)
        assert not errors, errors
