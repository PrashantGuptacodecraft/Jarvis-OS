"""Exercise dashboard keyboard navigation and accessible names in a real browser."""
import os
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(JARVIS_PROVIDER='local', JARVIS_DATA_DIR=tmp+'/data',
                          JARVIS_WORKSPACE=tmp+'/workspace')
        from desktop import desktop_server
        from jarvis.config import Settings
        with desktop_server(Settings()) as url, sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel='msedge' if os.name == 'nt' else None)
            page = browser.new_page()
            page.goto(url)
            expect(page.get_by_role('textbox', name='Mission objective')).to_be_visible()
            page.keyboard.press('Tab')
            expect(page.get_by_role('link', name='Skip to main content')).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.get_by_role('heading', level=1)).to_be_focused()

            def navigate(title):
                page.keyboard.press('Control+k')
                expect(page.get_by_role('dialog', name='Go to page')).to_be_visible()
                expect(page.get_by_role('searchbox', name='Find a page')).to_be_focused()
                page.keyboard.type(title)
                page.keyboard.press('Enter')
                expect(page.get_by_role('heading', level=1, name=title)).to_be_focused()

            navigate('Configuration')
            page.keyboard.press('Tab')
            expect(page.get_by_role('combobox', name='Voice input language')).to_be_focused()
            page.keyboard.press('End')
            page.keyboard.press('Tab')
            page.keyboard.press('Enter')
            expect(page.get_by_role('status')).to_have_text('Voice language saved.')
            page.keyboard.press('Control+k')
            page.keyboard.press('Escape')
            expect(page.get_by_role('button', name='Save language')).to_be_focused()
            navigate('Automation center')
            for name in ['Name','Objective','Repeat every (minutes; 5–43200)','First run (local time)']:
                page.keyboard.press('Tab')
                expect(page.get_by_label(name, exact=True)).to_be_focused()
            navigate('Command center')
            page.keyboard.press('Tab')
            expect(page.get_by_role('textbox', name='Mission objective')).to_be_focused()
            page.keyboard.type('create folder keyboard-review')
            for _ in range(3):
                page.keyboard.press('Tab')
            expect(page.get_by_role('button', name='Launch mission')).to_be_focused()
            page.keyboard.press('Enter')
            approve = page.get_by_role('button', name='Approve exact action')
            expect(approve).to_be_visible()
            expect(page.get_by_text('make_directory', exact=True)).to_be_visible()
            folder = Path(tmp, 'workspace', 'keyboard-review')
            assert not folder.exists()
            for name in ['Cancel mission','Deny','Approve exact action']:
                page.keyboard.press('Tab')
                expect(page.get_by_role('button', name=name, exact=True)).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.get_by_role('button', name='Speak response')).to_be_visible()
            assert folder.is_dir()
            browser.close()
    print('Keyboard navigation, accessible names, preferences and reviewed mission passed.')


if __name__ == '__main__':
    main()
