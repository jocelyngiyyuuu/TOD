const field = document.querySelector('#name');
const alias = document.querySelector('#alias');
const output = document.querySelector('#status');
const access = {origins:['https://www.instagram.com/*']};
async function check() {
  try {
    output.textContent = {
      off:'Đã tắt.', no_tab:'Hãy mở hộp thư rồi kiểm tra lại.',
      missing:'Không tìm thấy tên trong các dòng đang hiển thị. Kiểm tra tên và cuộn đến đúng dòng.',
      ambiguous:'Có nhiều tab hoặc nhiều dòng khớp. Đã tạm dừng.',
      read:'Đã tìm thấy dòng. Không thấy dấu chưa đọc.',
      unread:'Đã tìm thấy dòng có dấu chưa đọc.'
    }[await instagramStatus()];
  } catch { output.textContent = 'Không kiểm tra được. Hãy tải lại hộp thư và cấp quyền.'; }
}
document.querySelector('#save').onclick = async () => {
  const igTarget = field.value.trim().replace(/^@/, '').toLowerCase();
  if (!igTarget) { output.textContent = 'Hãy nhập tên.'; return; }
  if (!await chrome.permissions.request(access)) { output.textContent = 'Chưa được cấp quyền.'; return; }
  await chrome.storage.local.set({igTarget, igAlias: alias.value.trim()});
  await check();
};
document.querySelector('#stop').onclick = async () => {
  await chrome.storage.local.remove(['igTarget', 'igAlias']);
  alias.value = '';
  field.value = '';
  await chrome.permissions.remove(access);
  await check();
};
document.querySelector('#check').onclick = check;
chrome.storage.local.get(['igTarget', 'igAlias']).then(({igTarget, igAlias}) => {
  field.value = igTarget || '';
  alias.value = igAlias || '';
  return check();
});
async function showConnection() {
  const {igPoll} = await chrome.storage.session.get('igPoll');
  document.querySelector('#connection').textContent = Date.now() - igPoll < 45000
    ? 'TOD đang kết nối.' : 'Chưa thấy TOD kiểm tra trong 45 giây qua.';
}
showConnection();
setInterval(showConnection, 3000);
