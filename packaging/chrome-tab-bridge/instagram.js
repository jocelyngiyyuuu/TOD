// Executed in the isolated extension world. Never click a thread or return page text.
function inspectInbox(target, alias = '') {
  if (location.origin !== 'https://www.instagram.com' ||
      !/^\/direct\/inbox\/?$/.test(location.pathname)) return 'missing';
  const normalize = value => value.normalize('NFC').trim().replace(/^@/, '').replace(/\s+/g, ' ').toLowerCase();
  const names = new Set([target, alias].filter(value => typeof value === 'string').map(normalize).filter(Boolean));
  const matches = new Map();
  for (const row of document.querySelectorAll('[role="button"], a[href^="/direct/t/"]')) {
    if (!row.getClientRects().length || !row.querySelector('img')) continue;
    if (row.querySelector(':scope a[href^="/direct/t/"], :scope [role="button"] img')) continue;
    const label = row.querySelector('span[dir="auto"], span[dir="ltr"]') || row.querySelector('span');
    if (!label || label.childElementCount && label.querySelector('div,br')) continue;
    if (!names.has(normalize(label.textContent))) continue;
    matches.set(label, row);
  }
  if (matches.size !== 1) return matches.size ? 'ambiguous' : 'missing';
  const row = matches.values().next().value;
  if (row.querySelector('[aria-label="Unread" i], [aria-label="Unread message" i], [aria-label="Chưa đọc" i], [aria-label="Tin nhắn chưa đọc" i]')) return 'unread';
  for (const dot of row.querySelectorAll('div:empty, span:empty')) {
    const {width, height} = dot.getBoundingClientRect();
    if (width < 6 || width > 14 || Math.abs(width - height) > 1) continue;
    const style = getComputedStyle(dot);
    if (parseFloat(style.borderRadius) >= 3 &&
        /^rgb\((0, 149, 246|0, 100, 224|0, 132, 255|74, 93, 249)\)$/.test(style.backgroundColor))
      return 'unread';
  }
  return 'read';
}

async function instagramStatus() {
  const {igTarget, igAlias = ''} = await chrome.storage.local.get(['igTarget', 'igAlias']);
  if (!igTarget) return 'off';
  const tabs = (await chrome.tabs.query({url:'https://www.instagram.com/direct/inbox*'}))
    .filter(tab => !tab.incognito && /^https:\/\/www\.instagram\.com\/direct\/inbox\/?([?#].*)?$/.test(tab.url));
  if (tabs.length !== 1) return tabs.length ? 'ambiguous' : 'no_tab';
  const [answer] = await chrome.scripting.executeScript({
    target:{tabId:tabs[0].id}, func:inspectInbox, args:[igTarget, igAlias]
  });
  return ['read','unread','ambiguous','missing'].includes(answer?.result) ? answer.result : 'missing';
}
