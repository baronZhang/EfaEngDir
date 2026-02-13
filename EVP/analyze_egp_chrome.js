const { chromium } = require('playwright');

(async () => {
  console.log('Launching Chrome...');
  const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true
  });
  const context = await browser.newContext();
  const page = await context.newPage();
  
  console.log('Navigating to EGP Online...');
  try {
    page.on('request', request => {
      if (request.resourceType() === 'fetch' || request.resourceType() === 'xhr') {
        // console.log(`>> Request: ${request.method()} ${request.url()}`);
      }
    });
    
    page.on('response', async response => {
      const request = response.request();
      if (request.resourceType() === 'fetch' || request.resourceType() === 'xhr') {
        const url = response.url();
        if (url.includes('api/1.1/obj') || url.includes('msearch') || url.includes('search')) {
            console.log(`<< Interesting Response: ${response.status()} ${url}`);
            try {
              const data = await response.json();
              console.log('JSON Data snippet:', JSON.stringify(data).substring(0, 1000));
            } catch (e) {}
        }
      }
    });

    await page.goto('https://englishprofile.org/?menu=egp-online', { waitUntil: 'networkidle' });
    
    await page.screenshot({ path: '/Users/zwdm1/EfaEngDir/EVP/screenshots/egp_initial.png' });
    console.log('Initial screenshot saved.');

    // Wait for the Bubble app to load content
    await page.waitForSelector('table, .bubble-element', { timeout: 10000 }).catch(() => console.log('Timeout waiting for table'));

    // Extract filters
    const filters = await page.evaluate(() => {
      const results = {};
      // Bubble apps often use text labels next to inputs
      const elements = Array.from(document.querySelectorAll('.bubble-element.Dropdown, .bubble-element.Input, select, input'));
      return elements.map(el => ({
        type: el.tagName,
        placeholder: el.placeholder,
        text: el.innerText,
        className: el.className
      }));
    });
    console.log('Potential Filters:', JSON.stringify(filters, null, 2));

    // Look for CEFR levels specifically
    const cefrOptions = await page.evaluate(() => {
       const dropdowns = Array.from(document.querySelectorAll('.bubble-element.Dropdown'));
       return dropdowns.map(d => ({
         text: d.innerText,
         content: d.innerHTML.substring(0, 100)
       }));
    });
    console.log('Dropdowns:', JSON.stringify(cefrOptions, null, 2));

    // Try to trigger a search
    // In Bubble, we usually click a dropdown then select an option
    // This is hard without knowing the exact structure.
    // Let's try to find a button with "Search" or "Filter"
    const searchButton = await page.$('button:has-text("Search"), .bubble-element.Button:has-text("Search"), :has-text("Search")');
    if (searchButton) {
        console.log('Found search button, clicking...');
        await searchButton.click();
        await page.waitForTimeout(3000);
    }

    await page.screenshot({ path: '/Users/zwdm1/EfaEngDir/EVP/screenshots/egp_results.png' });

    // Extract table structure
    const tableInfo = await page.evaluate(() => {
      const table = document.querySelector('table') || document.querySelector('.bubble-element.RepeatingGroup');
      if (!table) return 'No table or RepeatingGroup found';
      
      const rows = Array.from(table.querySelectorAll('tr, .bubble-element.Group')).slice(0, 5);
      return rows.map(r => r.innerText.split('\n').filter(t => t.trim() !== ''));
    });
    console.log('Table Info:', JSON.stringify(tableInfo, null, 2));

  } catch (err) {
    console.error('Error during analysis:', err);
  } finally {
    await browser.close();
  }
})();
