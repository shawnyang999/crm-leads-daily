/* 客户信息 ListAll.asp：重置筛选后逐页抓取，GBK 解码 */
(async () => {
  await fetch('ListAll.asp?SubAction=killSession', { credentials: 'same-origin' });
  const dec = b => new TextDecoder('gbk').decode(b);
  const first = dec(await (await fetch('ListAll.asp?PN=1')).arrayBuffer());
  const m = first.match(/记录：<B[^>]*>\s*(\d+)\s*<\/B>条/);
  const total = m ? parseInt(m[1], 10) : 0;
  const pages = Math.ceil(total / 20);
  const rows = [];
  for (let pn = 1; pn <= pages; pn++) {
    const t = pn === 1 ? first : dec(await (await fetch('ListAll.asp?PN=' + pn)).arrayBuffer());
    const doc = new DOMParser().parseFromString(t, 'text/html');
    doc.querySelectorAll('table.table_1 tr').forEach(tr => {
      if (!tr.querySelector('input[name=cId]')) return;
      const td = tr.querySelectorAll('td');
      if (td.length < 14) return;
      rows.push([td[2].textContent.trim(), td[9].textContent.trim(), td[13].textContent.trim()]);
    });
  }
  return JSON.stringify({ total, pages, all: rows.length, rows });
})()
