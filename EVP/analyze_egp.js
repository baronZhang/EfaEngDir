const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();
  
  console.log('Navigating to EGP Online...');
  try {
    // Monitor network requests
    page.on('request', request => {
      if (request.resourceType() === 'fetch' || request.resourceType() === 'xhr') {
        console.log(`>> Request: ${request.method()} ${request.url()}`);
      }
    });
    
    page.on('response', async response => {
      const request = response.request();
      if (request.resourceType() === 'fetch' || request.resourceType() === 'xhr') {
        console.log(`<< Response: ${response.status()} ${response.url()}`);
        try {
          const contentType = response.headers()['content-type'];
          if (contentType && contentType.includes('application/json')) {
             const data = await response.json();
             console.log('JSON Data snippet:', JSON.stringify(data).substring(0, 500));
          }
        } catch (e) {
          // console.log('Error parsing JSON response');
        }
      }
    });

    await page.goto('https://englishprofile.org/?menu=egp-online', { waitUntil: 'networkidle' });
    
    await page.screenshot({ path: 'screenshots/egp_initial.png' });
    console.log('Initial screenshot saved.');

    // Analyze the page
    const analysis = await page.evaluate(() => {
      const selects = Array.from(document.querySelectorAll('select')).map(s => ({
        id: s.id,
        name: s.name,
        options: Array.from(s.options).map(o => o.text.trim())
      }));
      const buttons = Array.from(document.querySelectorAll('button, input[type="submit"], input[type="button"]')).map(b => ({
        text: b.innerText || b.value,
        id: b.id,
        className: b.className
      }));
      const tableHeaders = Array.from(document.querySelectorAll('table th')).map(th => th.innerText.trim());
      
      return { selects, buttons, tableHeaders };
    });

    console.log('--- Page Analysis ---');
    console.log('Selects:', JSON.stringify(analysis.selects, null, 2));
    console.log('Buttons:', JSON.stringify(analysis.buttons, null, 2));
    console.log('Table Headers:', analysis.tableHeaders);

    // Look for the total number of items
    const totalItems = await page.evaluate(() => {
      const bodyText = document.body.innerText;
      const match = bodyText.match(/of (\d+) items/i) || bodyText.match(/Displaying \d+ - \d+ of (\d+)/i);
      return match ? match[1] : 'Not found';
    });
    console.log('Total Items:', totalItems);

    // Try to click a filter or search to trigger AJAX
    console.log('Searching for CEFR A1 items...');
    // Looking at common IDs or names from previous analysis (if it had worked) or guessing
    // Based on common patterns:
    const cefrSelect = await page.$('select[name*="cefr"], select[id*="cefr"]');
    if (cefrSelect) {
      await cefrSelect.selectOption({ label: 'A1' });
      await page.waitForTimeout(1000);
    }
    
    const searchBtn = await page.$('button:has-text("Search"), input[value="Search"], .btn-primary');
    if (searchBtn) {
      console.log('Clicking search button...');
      await searchBtn.click();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(2000); // Extra wait for AJAX
    }

    await page.screenshot({ path: 'screenshots/egp_after_search.png' });
    console.log('After search screenshot saved.');

    // Extract table rows
    const rows = await page.evaluate(() => {
      const tableRows = Array.from(document.querySelectorAll('table tr')).slice(1, 10); // Skip header, take first 10
      return tableRows.map(tr => Array.from(tr.querySelectorAll('td')).map(td => td.innerText.trim()));
    });
    console.log('First 10 rows:', JSON.stringify(rows, null, 2));

    // Check pagination
    const pagination = await page.evaluate(() => {
      const nav = document.querySelector('.pagination, .pager, [class*="pagination"]');
      return nav ? nav.innerText : 'No pagination found';
    });
    console.log('Pagination:', pagination);

  } catch (err) {
    console.error('Error:', err);
  } finally {
    await browser.close();
  }
})();
