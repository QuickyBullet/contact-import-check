// Node 18+, no packages. Run from the repository root.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
for(const name of ['contacts.html','projects/inventory-import-preflight/inventory.html']){
  const html=fs.readFileSync(name,'utf8');
  const code=html.split('<script>')[1].split('</script>')[0];
  new vm.Script(code);
  const {stock,samples,check,makeDemo,followup,output,encode,cell}=vm.runInNewContext(
    code.split('const $=id')[0]+'\n;({stock,samples,check,makeDemo,followup,output,encode,cell})');
  const files=makeDemo(stock);
  assert.equal(files.length,5);
  assert.ok(files.reduce((s,x)=>s+Buffer.byteLength(x),0)<25000000);
  const data=check(stock,files);
  assert.equal(data.total,50000);
  assert.equal(data.columns.length,50);
  assert.deepEqual({...data.counts},stock?{Ready:24000,Skip:500,Review:500}:{Ready:38000,Skip:1000,Review:1000});
  for(const action of ['Ready','Review','audit']){
    const rows=output(data,action);
    assert.equal(rows.length-1,action==='audit'?data.rows.length:data.counts[action]);
    assert.ok(rows.every(row=>row.length===rows[0].length));
    assert.ok(encode(rows.slice(0,3)).includes('\r\n'));
  }
  assert.throws(()=>check(stock,[...files,files[1]]),/1–4/);
  assert.throws(()=>check(stock,[files[0]+'\n'+files[0].split('\n')[1],...files.slice(1)]),/50,000/);
  assert.throws(()=>check(stock,[files[0],'wrong,'+files[1]]),/columns/);
  assert.throws(()=>check(stock,[files[0],files[1],files[2].replace('extra0','other')]),/same headers/);
  assert.equal(cell('=1'),'"\'=1"');
  const small=check(stock,stock?samples.slice(0,2):samples.slice(3));
  if(stock){
    assert.deepEqual({...small.counts},{Ready:2,Review:5,Skip:1});
    assert.equal(small.rows.find(r=>r.key==='0074').after,'0');
    assert.equal(small.rows.find(r=>r.key==='74').status,'Skip');
    assert.equal(small.rows.find(r=>r.key==='TEE-M').status,'Review');
    assert.equal(followup(small,samples[2]).find(r=>r[0]==='TEE-L')[5],'Check');
    assert.equal(followup(small,'sku,current_stock\n0074,0')[1][5],'Missing');
    assert.throws(()=>check(true,['sku,current_stock\nX,3\nX,4','sku,new_stock\nX,5']),/catalog/);
    assert.equal(check(true,['sku,current_stock\nX,4','sku,new_stock\nX,7','sku,new_stock\nX,9']).counts.Review,2);
    assert.equal(data.rows.filter(r=>r.key==='SKU-24500'&&r.status==='Review').length,2);
    const updated=samples[0].replace('mug,12','mug,0').replace('large,11','large,13');
    assert.equal(check(true,[updated,samples[1]]).counts.Ready,0);
  }else{
    assert.deepEqual({...small.counts},{Ready:4,Review:5,Skip:3});
    const ready=output(small,'Ready');
    assert.equal(check(false,[samples[3].trim()+'\n'+encode(ready.slice(1)),samples[4]]).counts.Ready,0);
    assert.equal(data.rows.filter(r=>r.reason.startsWith('Opt-out')).length,500);
    assert.equal(data.rows.filter(r=>r.reason.startsWith('Shared')).length,500);
    const h='id,name,email,company,opt_out\n',x='1,Sam,x@example.org,B,no';
    assert.equal(check(false,[h+x.replace('no','yes'),h+x]).counts.Review,1);
    assert.equal(check(false,[h,h+x,h+x.replace('1','2').replace('no','')]).counts.Review,2);
    assert.throws(()=>check(false,[h,h+x,h+x]),/repeated ID/);
    assert.equal(check(false,[h,h+x.replace('Sam','"Doe, Sam"')]).counts.Ready,1);
    assert.equal(check(false,[h,h+x.replace('Sam','=1')]).counts.Review,1);
    assert.equal(check(false,[h,h+x,h+x.replace('1','2').replace('Sam','Other')]).counts.Review,2);
  }
  // Exercise the event handlers with an in-memory DOM test double.
  class Element {
    constructor(){this.value='';this.children=[];this.parentElement={parentElement:{}}}
    append(...items){this.children.push(...items)}
    replaceChildren(){this.children=[]}
    insertRow(){const row=new Element();this.append(row);return row}
    insertCell(){return new Element()}
  }
  const elements=new Map(Array.from(html.split('<script>')[0].matchAll(/\bid="([^"]+)"/g),m=>[m[1],new Element()]));
  const get=id=>elements.get(id);
  vm.runInNewContext(code,{document:{getElementById:get,createElement:()=>new Element()}});
  assert.equal(get('records').children.length,5);
  get('large').onclick();
  assert.equal(get('records').children.length,75);
  get('next').onclick();
  assert.match(get('range').textContent,/76–150/);
  get('query').value=stock?'SKU-24500':'shared0@example.org';
  get('query').oninput();
  assert.equal(get('records').children.length,2);
  get('small').onclick();
  assert.equal(get('records').children.length,5);
  console.log(name, data.total, data.counts, 'passed');
}
