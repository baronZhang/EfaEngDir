const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 }
  });
  const page = await context.newPage();

  const urls = [
    'https://english.com/gse/teacher-toolkit/user/lo',
    'https://english.com/gse/teacher-toolkit/user/grammar',
    'https://english.com/gse/teacher-toolkit/user/vocabulary'
  ];

  for (const url of urls) {
    console.log(`Navigating to ${url}...`);
    try {
      await page.goto(url, { waitUntil: 'networkidle' });
      const name = url.split('/').pop();
      await page.screenshot({ path: `/Users/zwdm1/EfaEngDir/GSE/${name}.png`, fullPage: true });
      
      const data = await page.evaluate(() => {
        return {
          title: document.title,
          tabs: Array.from(document.querySelectorAll('nav, [role="tablist"]')).map(el => el.innerText),
          filters: Array.from(document.querySelectorAll('select, .filter-section, [role="combobox"]')).map(el => el.innerText || el.placeholder),
          buttons: Array.from(document.querySelectorAll('button')).map(el => el.innerText)
        };
      });
      console.log(`Data for ${url}:`, JSON.stringify(data, null, 2));
    } catch (e) {
      console.error(`Failed to load ${url}: ${e.message}`);
    }
  }

  await browser.close();
})();
