const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  const urls = [
    'https://english.com/gse/teacher-toolkit/user/lo',
    'https://english.com/gse/teacher-toolkit/user/grammar',
    'https://english.com/gse/teacher-toolkit/user/vocabulary'
  ];

  for (const url of urls) {
    console.log(`Checking ${url}...`);
    try {
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
        await page.waitForTimeout(5000); // Wait for SPAs
        
        const name = url.split('/').pop();
        await page.screenshot({ path: `../${name}.png` });
        
        const info = await page.evaluate(() => {
          return {
            title: document.title,
            navLinks: Array.from(document.querySelectorAll('a')).map(a => a.innerText.trim()).filter(t => t.length > 2),
            buttons: Array.from(document.querySelectorAll('button')).map(b => b.innerText.trim()).filter(t => t.length > 2)
          };
        });
        console.log(`Result for ${name}:`, JSON.stringify(info));
    } catch (e) {
        console.error(`Failed ${url}: ${e.message}`);
    }
  }
  await browser.close();
})();
