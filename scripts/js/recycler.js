/* 系统公海 Recycler.asp：中文参数必须走原生表单提交（GBK），不能用 fetch+URLSearchParams */
(async () => {
  const f = [...document.forms].find(x => (x.action || '').includes('subAction=searchItem'));
  if (!f) return JSON.stringify({ error: '找不到公海筛选表单' });
  const names = ['Company', 'TimeBegin', 'TimeEnd', 'ETimeBegin', 'ETimeEnd', 'Mobile', 'Area', 'Squares', 'Tel', 'Type', 'SHYN', 'Start', 'User', 'Source', 'zdyseach', 'zdyseachwb'];
  const set = (n, v) => { const e = f.elements[n]; if (e) e.value = v; };
  const query = (type) => new Promise(res => {
    names.forEach(n => set(n, ''));
    set('TimeBegin', __BEGIN__);
    set('TimeEnd', __END__);
    set('zdyseach', '运营专员');
    set('zdyseachwb', __NAME__);
    set('Type', type);
    const old = document.getElementById('__q');
    if (old) old.remove();
    const fr = document.createElement('iframe');
    fr.id = '__q'; fr.name = '__q'; fr.style.display = 'none';
    document.body.appendChild(fr);
    let done = false;
    const finish = v => { if (done) return; done = true; res(v); };
    fr.onload = () => {
      const txt = (fr.contentDocument && fr.contentDocument.body && fr.contentDocument.body.innerText) || '';
      const m = txt.match(/记录：\s*(\d+)\s*条/);
      finish(m ? parseInt(m[1], 10) : -1);
    };
    fr.onerror = () => finish(-2);
    setTimeout(() => finish(-3), 20000);
    f.target = '__q';
    f.submit();
  });
  const types = ['', '潜在意向', '有意向-无法满足', '无意向', '未联系上'];
  const out = [];
  for (const t of types) out.push(await query(t));
  return JSON.stringify({ name: __NAME__, counts: out });
})()
