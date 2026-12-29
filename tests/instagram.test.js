const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const src = require('node:fs').readFileSync(__dirname+'/../packaging/chrome-tab-bridge/instagram.js','utf8');
const url = 'https://www.instagram.com/direct/inbox/';
test('only one regular inbox can supply a status',async () => {
  let tabs = [{url,id:2}], calls = 0;
  const chrome = {storage:{local:{get:async()=>({igTarget:'demo'})}},
    tabs:{query:async()=>tabs}, scripting:{executeScript:async opts=>{
      assert.equal(opts.target.tabId,2); calls++; return [{result:'unread'}];
    }}};
  const status = vm.runInNewContext(src+';instagramStatus',{chrome});
  assert.equal(await status(),'unread');
  tabs.push({url,id:3});
  assert.equal(await status(),'ambiguous');
  tabs = [{url:url+'bad',id:3},{url,id:1,incognito:true}];
  assert.equal(await status(),'no_tab');
  assert.equal(calls,1);
});
test('does not inspect other origins or individual messages',()=>{
  for(const href of ['https://example.org/direct/inbox/', 'https://www.instagram.com/direct/t/123/']){
    assert.equal(vm.runInNewContext(src+';inspectInbox("demo")',{location:new URL(href)}),'missing');
  }
});
test('exact handle or nickname, never two conversations', async () => {
  let labels = [];
  const document = {querySelectorAll:()=>labels.map(textContent=>({
    getClientRects:()=>[{}],
    querySelector:selector=>selector==='img'||selector.startsWith('[aria-label')?{}:
      selector.startsWith('span')?{textContent}:null
  }))};
  const settings = {igTarget:'demo'};
  const chrome = {storage:{local:{get:async()=>settings}},
    tabs:{query:async()=>[{id:1,url}]},scripting:{executeScript:async({func,args})=>[{result:func(...args)}]}};
  const status = vm.runInNewContext(src+';instagramStatus',{chrome,document,location:new URL(url)});
  labels = ['@Demo'];
  assert.equal(await status(),'unread');
  labels = ['MÈO  NHỎ'.normalize('NFD')];
  assert.equal(await status(),'missing');
  settings.igAlias = 'Mèo nhỏ';
  assert.equal(await status(),'unread');
  labels.push('demo');
  assert.equal(await status(),'ambiguous');
  labels = ['Mèo nhỏ 2','demo123',''];
  assert.equal(await status(),'missing');
});
