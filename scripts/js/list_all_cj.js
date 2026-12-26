/* 成交客户 ListAll_cj.asp：全量核查本月录入新增与本月成交条数 */
(async () => {
  await fetch('ListAll_cj.asp?SubAction=killSession', { credentials: 'same-origin' });
  const dec = b => new TextDecoder('gbk').decode(b);
  const first = dec(await (await fetch('ListAll_cj.asp?PN=1')).arrayBuffer());
  const m = first.match(/记录：<B[^>]*>\s*(\d+)\s*<\/B>条/);
  const total = m ? parseInt(m[1], 10) : 0;
  const pages = Math.ceil(total / 20);
  const rows = [];
  for (let pn = 1; pn <= pages; pn++) {
    const t = pn === 1 ? first : dec(await (await fetch('ListAll_cj.asp?PN=' + pn)).arrayBuffer());
    const doc = new DOMParser().parseFromString(t, 'text/html');
    doc.querySelectorAll('table.table_1 tr').forEach(tr => {
      if (!tr.querySelector('input[name=cId]')) return;
      const td = tr.querySelectorAll('td');
      if (td.length < 14) return;
      rows.push([td[2].textContent.trim(), td[10].textContent.trim(), td[13].textContent.trim()]);
    });
  }
  const prefix = __PREFIX__;
  const decEnter = rows.filter(r => r[0].startsWith(prefix));
  const decClose = rows.filter(r => r[1].startsWith(prefix));
  return JSON.stringify({
    total, pages, all: rows.length,
    decEnter: decEnter.length, decClose: decClose.length,
    decEnterRows: decEnter, decCloseRows: decClose
  });
})()
