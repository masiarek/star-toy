const el=id=>document.getElementById(id);
const repo='https://github.com/masiarek/star-toy/blob/main/';
const library='https://github.com/masiarek/star-voting-library/blob/71571a95c36ea0099ab4df3745c4c74f66567b1e/01_STAR/02_Examples/cases/';
const lab='explorer.html';
const tracks=['Start here · Hidden sums','Explore the math','Apply it to voting'];
const terms={
  'Homomorphic encryption':'Encryption that lets you calculate on encrypted values. Here multiplying encrypted pairs produces an encryption of a sum.',
  'm · Plaintext':'The original number. For example, 3.',
  'p · Modulus':'Divide by this number and keep the remainder. Our first example uses 23.',
  'g · Base or generator':'Repeatedly multiply by this number to visit each value in the cycle. Here we use 4.',
  'q · Order':'Steps before powers of the base return to 1. For 4 modulo 23 this takes 11 steps.',
  'x · Secret key':'The private exponent. Here it is 3, visible so you can check every step.',
  'h · Public key':'A value anyone can use to encrypt. Here h = 4³ mod 23 = 18.',
  'r · Nonce':'A fresh number used for one encryption. The examples deliberately use predictable choices.',
  'a, b · Ciphertext':'The encrypted number is a pair. The first component helps remove the mask, and the second contains the masked power.',
  'D · Mask':'The factor hiding the encoded total. For our first pair of numbers it is 18.',
  'Inverse':'A multiplier that undoes another multiplier. For example, 18 × 9 leaves remainder 1 when divided by 23.',
  'Discrete logarithm':'Which exponent produced this value? For base 4 modulo 23, the smallest exponent giving 12 is 5.',
  'Trustee':'One of the people whose contributions allow a total to be opened.',
  'STAR':'Score Then Automatic Runoff. Add scores, then compare the two finalists on each ballot.',
  'Audit':'A check of claims against available evidence. Arithmetic alone cannot establish voter intent.'
};
function glossary(query=''){
  el('search').value=query;
  const draw=()=>{
    const q=el('search').value.trim().toLowerCase();
    el('definitions').innerHTML=Object.entries(terms).filter(([k,v])=>q.length===1?k.split(' · ')[0].split(', ').includes(q)||k.startsWith(q)||k.startsWith(q.toUpperCase()+' ·'): (k+' '+v).toLowerCase().includes(q))
      .map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')||'Try “nonce”, “mask” or “order”.';
  };
  el('search').oninput=draw;
  draw();
  el('dictionary').showModal();
  el('search').focus();
}
el('terms').onclick=()=>glossary();
function term(t){return `<button class="term" data-term="${t}">${t}</button>`}
document.addEventListener('click',e=>{if(e.target.dataset.term) glossary(e.target.dataset.term)});
const lessons=[
  ['Two hidden numbers','Can you add without looking inside?',
   'Imagine two friends each putting a number in a sealed envelope. You want the sum. Ordinary envelopes cannot calculate, but a special encryption rule lets a counter combine two sealed numbers.',
   'Change one number. Take the counter’s view, then let the key holder open the result.',
   'Who needs the secret key to multiply the pairs?',['The counter','Only the person opening the result needs it','Both friends'],'The counter uses ordinary multiplication on the two pairs. Opening the result uses the key.',1,
   'If you know your own number and the sum, you can subtract to find the other number. Even a correct total can reveal information.'],
  ['Why multiplication adds','Where does the addition happen?',
   'Write 2 as two factors of 4, and 3 as three factors of 4. Multiplying those groups joins all five factors. The number of factors is called the exponent.',
   'Move either slider and count the factors. A group with zero factors has value 1.',
   'What exponent do you get from 4² × 4⁴?',['6','8','24'],'Two factors joined to four factors make six. The base stays 4.',0,
   'This encoding is easy to reverse. You still need a mask to hide the inputs.'],
  ['Hide each number','Why send two numbers for one?',
   'Keep numbers small by dividing by 23 and keeping the remainder. For example, 64 becomes 18. Encryption hides each power with a multiplier called a mask. A helper number travels with it so the key holder can undo the mask later.',
   'Open a calculation below. Change only the second mask and watch which numbers change.',
   'If you change the mask but keep the input, what must stay the same?',['The encrypted pair','The helper','The recovered number'],'A fresh mask can change both parts of a pair. The key holder must still recover the same number.',2,
   'Keep encoding and encryption separate. Encoding puts the number in an exponent. Encryption hides the encoded value.'],
  ['Open the sum','How do two masks come off at once?',
   'The counter multiplies the two helpers together and the two masked values together. The combined pair hides the sum. The key holder removes one combined mask and looks up the exponent.',
   'Predict the sum, then open the pair. Expand any calculation to check the arithmetic.',
   'We opened a power and got 12. The list begins 1, 4, 16, 18, 3, 12. What was the sum?',['12','5','6'],'Start at exponent 0 for the first 1. It takes five multiplications by 4 to reach 12.',1,
   'You now know additive homomorphic encryption. The operation on encrypted inputs produces an encryption of their sum. This example does not support arbitrary calculations.'],
  ['Remainders and primes','Why use a clock with 23 positions?',
   'Modulo means keep the remainder. A prime has exactly two positive divisors, 1 and itself. For a prime modulus every nonzero slot has an undo multiplier.',
   'Compare 6 and 23. Which divisors can you find?',
   'What is 64 mod 23?',['2','18','23'],'Two whole turns use 46 steps. The remaining 18 determine the position.',1,
   'Clocks work with any positive modulus. Primality is useful here because we want to undo multiplication.'],
  ['Cycles and limits','Can 11 look like zero?',
   'Multiply by 4 repeatedly, keeping remainders modulo 23. The values return to 1 after 11 steps. These reachable values form a cyclic group. Its size is 11, the order of 4.',
   'Compare exponents 0 and 11, then 5 and 16. Look for the first repeated value.',
   'What is 4²⁵ mod 23?',['1','4','18'],'25 = 2 × 11 + 3. The third power gives 64 mod 23 = 18.',2,
   'The modulus controls remainders. The order controls repetition. Keep the largest possible sum smaller than the order.'],
  ['Undo multiplication','What is division on a clock?',
   'Look for a number that multiplies your mask back to 1. This is the modular inverse. It exists exactly when the greatest common divisor (GCD) of the mask and modulus is 1.',
   'Find the inverse of 18 modulo 23. Then switch to modulus 12. Try a mask of 6.',
   'Which number undoes multiplication by 18 modulo 23?',['9','5','18'],'18 × 9 = 162 = 7 × 23 + 1. That remaining 1 leaves the original value unchanged.',0,
   'Multiply your proposed inverse by the mask and check the remainder before using it.'],
  ['Find the exponent','Can you work backwards from 12?',
   'A discrete logarithm asks how many times you multiplied by the base. Small totals let us search a short list. Large groups and unrestricted exponents make this a very different problem.',
   'Pick a target and step through powers until you reach it. Some targets never appear.',
   'If 4⁵ and 4¹⁶ give the same remainder, which input did we start with?',['Always 5','Always 16','We need an input range'],'Both match. Knowing that the input lies between 0 and 10 makes 5 the unique answer.',2,
   'An efficient lookup for a tiny range of possible totals is part of the design. Tiny demonstration keys offer no practical secrecy.'],
  ['Share the key','Must one person know the secret?',
   'Three trustees each contribute a number derived from the combined pair. They can cooperate to open the sum without handing their individual keys to the counter.',
   'Ask the trustees for their contributions one by one. Try withdrawing one after opening.',
   'Two of three trustees respond. Can this toy open the result?',['Yes','No'],'This example requires all three. A two-of-three threshold scheme would use a different setup.',1,
   'Sharing responsibility for opening does not prove that each contribution was computed correctly.'],
  ['Count a STAR election','How does the runoff work?',
   'In Score Then Automatic Runoff, each voter scores every candidate from 0 to 5. The two highest totals advance. Each voter gives one runoff vote to their higher-rated finalist. Equal ratings give neither finalist a vote.',
   'Start with the instruments. Which voter gives Accordion and Cello the same score? Predict before counting.',
   'A voter scores the finalists 1 and 0. How many runoff votes go to the first?',['Zero','One','Five'],'A narrow preference and a wide preference each count once.',1,
   'Try the Ann/Bob/Cal and ice cream examples next. Change just one rating and predict both rounds.'],
  ['Keep the comparisons','Can the score leader lose?',
   'Two totals tell you how many points each candidate received. They lose the information about which candidate each person preferred. Before encryption the device records both directions of each possible comparison as zeros and ones.',
   'Count the reversal election. Find the candidate who gets two narrow preferences but loses the score round.',
   'How many directional comparisons are needed for four candidates?',['4','6','12'],'Four candidates each have three possible opponents. Six pairs need two directions apiece.',2,
   'Only open the comparisons you need. The simplified toy-v1 rules can require an extra comparison for a second-place tie.'],
  ['Question the result','Can correct addition produce a wrong winner?',
   'Compare the shared record with a private replay. The counter can add exactly what it received even if a device supplied one incorrect preference.',
   'Inspect the reported totals before revealing voter 1’s original scores.',
   'Can correct arithmetic alone prove the device encoded the voter’s intent?',['No','Yes'],'Reproducing a count only checks what was supplied. The missing link is evidence about the original choice.',0,
   'Ask which evidence was available to the observer. This exercise models the discrepancy. The Python auditor independently checks public records.'],
  ['Meet ElectionGuard','What changes when the encoding base changes?',
   'Compare two ways to encode a number. The tutorial puts the score on the base 4. The ElectionGuard form demonstrated here puts it on the public key. The lookup must use the matching base.',
   'Change the score. Compare the two encrypted pairs using identical tiny classroom parameters.',
   'In the ElectionGuard form, which base decodes the unmasked score?',['The modulus','The public key','Always 4'],'The remaining power is the public key raised to the score.',1,
   'Only the ciphertext formula is illustrated. Real election systems require additional protocols, evidence and review.']
];
const key='star-lessons-1';
let done=new Set(), last=0;
const mobile=()=>matchMedia('(max-width:780px)').matches;
el('outline').open=!mobile();
function offline(){el('storage').textContent='Progress is available in this tab only.'}
try{
  const saved=JSON.parse(localStorage.getItem(key)||'{}');
  done=new Set((saved.done||[]).filter(i=>lessons[i]));
  last=lessons[saved.last]?saved.last:0;
}catch{offline()}
function save(){
  try{localStorage.setItem(key,JSON.stringify({last,done:[...done]}))}catch{offline()}
}
function link(i){return `<a href="#${i}" ${location.hash==='#'+i?'aria-current="step"':''}>${done.has(i)?'✓ ':''}${i+1}. ${lessons[i][0]}</a>`}
function progress(){
  el('progress').textContent=done.size+' of 13 checks passed';
  document.querySelector('progress').value=done.size;
  el('links').innerHTML='<a href="#basics">Math warm-up</a>'+lessons.map((_,i)=>([0,4,8].includes(i)?`<h3>${tracks[i/4]}</h3>`:'')+link(i)).join('');
}
el('clear').onclick=()=>{
  if(confirm('Clear your lesson progress on this device?')){done.clear();last=0;save();location.hash='course';progress()}
};
const button=(text,id)=>`<button id="${id}">${text}</button>`;
const detail=(title,text)=>`<details class="step"><summary>${title}</summary>${text}</details>`;
const slider=(id,title,value,min=0,max=5)=>`<label>${title} <output id="${id}Value">${value}</output>
<input type="range" min="${min}" max="${max}" id="${id}" value="${value}"></label>`;
const num=id=>Number(el(id).value);
const pair=v=>'('+v.join(', ')+')';
const powerList=Array.from({length:11},(_,i)=>power(4,i,23));
function activity(html,draw){
  el('lab').innerHTML=html+'<div id="result" aria-live="polite"></div>';
  el('lab').oninput=e=>{
    if(e.target.type==='range')el(e.target.id+'Value').value=e.target.value;
    draw();
  };
  draw();
}
function show(html){el('result').innerHTML=html}
function numbers(i){
  let r=7;
  const inputs=`<div class="row">${slider('a','First number',2)}${slider('b','Second number',3)}</div>`;
  function draw(){
    const a=num('a'),b=num('b'), x=encodePair(a,5,tiny), y=encodePair(b,r,tiny), combined=combine([x,y],23);
    if(i===0){
      show(button('Seal both numbers','seal'));
      el('seal').onclick=()=>{
        el('inputs').hidden=true;el('reset').hidden=false;
        show(`<div class="result">Counter’s view · Two encrypted pairs<br><b>${pair(x)} &nbsp; ${pair(y)}</b></div>
          ${button('Combine the pairs','combine')}`);
        el('combine').onclick=()=>{
          show(`<p>The counter multiplied matching parts of ${pair(x)} and ${pair(y)} and kept remainders after division by 23.</p>
            ${detail('Show the two multiplications',`${x[0]} × ${y[0]} = ${x[0]*y[0]}, remainder ${combined[0]}<br>${x[1]} × ${y[1]} = ${x[1]*y[1]}, remainder ${combined[1]}`)}
            <div class="result">Combined pair <b>${pair(combined)}</b></div>${button('Open with the key','open')}`);
          el('open').onclick=()=>show(`<div class="result">The key holder recovered <b>${opening(combined,tiny,10).total}</b> from ${pair(combined)}.</div>
            Neither input needed to be opened separately. This is ${term('homomorphic encryption')}. The separate views are simulated.`);
        };
      };
    }else if(i===1){
      const factors=n=>Array(n).fill('4').join(' × ')||'1';
      show(`<div class="result">(<b>${factors(a)}</b>) × (${factors(b)})<br>4<sup>${a}</sup> × 4<sup>${b}</sup> = 4<sup>${a+b}</sup> = ${4**(a+b)}</div>
        ${detail('Why keep only the remainder?',`${4**(a+b)} divided by 23 leaves ${powerList[a+b]}. Small remainders let us do each step by hand.`)}`);
    }else if(i===2){
      const explain=(m,n,c)=>detail(`Input ${m} → pair ${pair(c)}`,`
        <p>Encode · 4<sup>${m}</sup> mod 23 = ${powerList[m]}</p>
        <p>Helper · 4<sup>${n}</sup> mod 23 = ${c[0]}</p>
        <p>Mask · 18<sup>${n}</sup> mod 23 = ${power(18,n,23)}</p>
        <p>Hide · ${powerList[m]} × ${power(18,n,23)} mod 23 = ${c[1]}</p>`);
      show(`<p>The ${term('public key')} is 18. The first ${term('nonce')} is 5 and the second is ${r}.</p>
        ${explain(a,5,x)}${explain(b,r,y)}${button('Change second nonce','nonce')}
        ${detail('Where did 18 come from?', 'The secret exponent is 3. The public key is 4³ mod 23 = 18. We use fixed demonstration nonces so you can repeat the example.')}`);
      el('nonce').onclick=()=>{r=r===10?7:r+1;draw();el('nonce').focus()};
    }else{
      const [u,v]=combined;
      show(`<div class="result">${pair(x)} × ${pair(y)} → <b>${pair(combined)}</b></div>
        ${detail('Check the counter',`${x[0]} × ${y[0]} mod 23 = ${u}<br>${x[1]} × ${y[1]} mod 23 = ${v}`)}
        ${button('Open the total','open')}<div id="opened"></div>`);
      el('open').onclick=()=>{
        const {mask,inverse,code,total}=opening(combined,tiny,10);
        el('opened').innerHTML=`<div class="result">Recovered sum <b>${total}</b></div>
          ${detail('1 · Recover the mask',`The secret exponent is 3. Cubing the helper gives ${u}³ mod 23 = ${mask}. This works because the public key is 4³ mod 23.`)}
          ${detail('2 · Undo it',`${mask} × ${inverse} mod 23 = 1. Multiply the masked value by that ${term('inverse')}.<br>${v} × ${inverse} mod 23 = ${code}.`)}
          ${detail('3 · Count the steps',`${powerList.slice(0,total+1).join(' → ')}<br>Starting at 1, we reached ${code} after ${total} steps.`)}`;
      };
    }
  }
  activity(`<div id="inputs">${inputs}</div>${i===0?button('Start over','reset'):''}`,draw);
  if(i===0){
    el('reset').hidden=true;
    el('reset').onclick=()=>{el('inputs').hidden=false;el('reset').hidden=true;draw()};
  }
}
function mathematics(i){
  if(i===4)activity(slider('p','Modulus',23,2,30)+slider('x','Number',64,0,100),()=>{
    const p=num('p'), x=num('x'), divisors=Array.from({length:p},(_,k)=>k+1).filter(k=>p%k===0);
    show(`<div class="result">${x} = ${Math.floor(x/p)} × ${p} + <b>${x%p}</b><br>Divisors of ${p} · ${divisors.join(', ')}<br>${divisors.length===2?'Prime':'Composite'}</div>`);
  });
  if(i===5)activity(slider('m','Exponent',5,0,33),()=>{
    const m=num('m');
    show(`<div class="result">${m} = ${Math.floor(m/11)} full turns × 11 + ${m%11}<br>4<sup>${m}</sup> mod 23 = <b>${powerList[m%11]}</b></div>`);
  });
  if(i===6)activity('<label>Modulus <select id="p"><option>23</option><option>12</option></select></label>'+slider('mask','Mask',18,1,22)+slider('guess','Try a multiplier',1,1,22),()=>{
    const p=num('p');
    for(const id of ['mask','guess']){
      el(id).max=p-1;el(id+'Value').value=el(id).value;
    }
    const a=num('mask'),b=num('guess'),v=a*b%p;
    let x=a,y=p;
    while(y)[x,y]=[y,x%y];
    show(`<div class="result">${a} × ${b} mod ${p} = <b>${v}</b><br>GCD = ${x}. ${x!==1?'No inverse exists.':v===1?'You found the inverse!':'Aim for remainder 1.'}</div>`);
  });
  if(i===7)activity(slider('target','Target',12,1,22)+slider('step','Exponent',0,0,10),()=>{
    const k=num('step'),t=num('target');
    show(`<div class="result">${powerList.slice(0,k+1).join(' → ')}<br>${powerList[k]===t?'Found it at exponent '+k:k===10?(powerList.includes(t)?'You passed it. Step back.':'The cycle is complete. This target is unreachable.'):'Compare the last number with your target.'}</div>`);
  });
}
const elections=[
  ['Instruments',['Accordion','Banjo','Cello'],[[3,1,3],[0,0,1],[0,0,5]],'homomorphic_tally_c3_b3'],
  ['Three friends',['Ann','Bob','Cal'],[[5,4,0],[3,5,2],[0,3,5]],'bv2187_qrw6wb_ann-bob-cal'],
  ['Ice cream',['Choco','Almond','Vanilla','Strawberry'],[[0,2,3,5],[0,2,3,5],[0,2,5,3]],'04b_c4_b3_display-options-all'],
  ['Score reversal',['A','B','C','D'],[[5,4,0,1],[5,4,1,0],[0,5,5,0]],null]
];
function ballot(example){
  const [,names,rows,source]=elections[example];
  el('lab').innerHTML=`<label>Example <select id="example">${elections.map(([name],k)=>`<option value="${k}" ${k===example?'selected':''}>${name}</option>`).join('')}</select></label>
    <div class="scroll"><table><thead><tr><th>Voter</th>${names.map(n=>`<th>${n}</th>`).join('')}</tr></thead>
    <tbody>${rows.map((row,v)=>`<tr><th>${v+1}</th>${row.map((m,j)=>`<td><select class="rating" aria-label="Voter ${v+1}, ${names[j]}">${[0,1,2,3,4,5].map(k=>`<option ${m===k?'selected':''}>${k}</option>`).join('')}</select></td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <p>${button('Encrypt and count','count')} ${button('Reset ballots','restore')}</p>
    <div id="result" aria-live="polite"></div>
    <p>${source?`<a href="${library+source}.yaml">Original ballots and answer · STAR Voting Library</a>`:`<a href="${repo}scenarios/S3.toml">S3 reversal fixture</a>`}</p>
    <p>Three fictional ballots, one seat, simplified toy-v1 tie rules. The browser simulates all roles and opens only aggregate pairs.</p>`;
  el('example').onchange=()=>ballot(num('example'));
  el('restore').onclick=()=>ballot(example);
  el('lab').oninput=()=>show('');
  el('count').onclick=()=>{
    const votes=Array.from(el('lab').querySelectorAll('tbody tr'),tr=>Array.from(tr.querySelectorAll('select'),s=>Number(s.value)));
    const r=election(votes);
    const label=slot=>slot.map(k=>names[k]).join(' > ');
    const trace=r.opened.map(({slot,pair:aggregate,total})=>`<p>${label(slot)} · ${r.encrypted[r.slots.indexOf(slot)].map(pair).join(' × ')} → ${pair(aggregate)} → ${total}</p>`).join('');
    show(`<div class="result">Scores · ${names.map((n,j)=>n+' '+r.totals[j]).join(', ')}
      ${r.finalists?`<p>Runoff · ${r.finalists.map((j,k)=>names[j]+' '+r.runoff[k]).join(', ')} · Equal ratings ${r.runoff[2]}</p>`:''}
      <p>${r.reason} <b>${r.winner===null?'No decision':names[r.winner]+' wins'}</b></p></div>
      ${detail('See the encrypted count',`Each of 3 devices encrypted ${r.slots.length} entries using p = 2039, g = 4 and public key 727. Each line shows three pairs, their product and the decoded total. “A > B” counts voters who prefer A to B.${trace}`)}`);
  };
}
function applications(i){
  if(i===8){
    const values=[211,457,890].map(x=>power(529,x,2039));
    activity(`<p>Combined pair (529, 854) · modulus 2039</p><div class="row">${values.map((_,k)=>`<label><input type="checkbox" id="t${k}"> Trustee ${k+1}</label>`).join('')}</div>`,()=>{
      const ready=values.filter((_,k)=>el('t'+k).checked);
      if(ready.length<3)return show(`<p>Contributions · ${ready.join(', ')||'none'}. Waiting for ${3-ready.length}.</p>`);
      const r=opening([529,854],group,15);
      show(`<div class="result">${r.shares.join(' × ')} mod 2039 = ${r.mask}<br>
        854 × ${r.inverse} mod 2039 = ${r.code} = 4<sup>${r.total}</sup> mod 2039<br><b>Total ${r.total}</b></div>`);
    });
  }
  if(i===9||i===10)ballot(i===9?0:3);
  if(i===11){
    const rows=elections[3][2];
    const faulty=election(rows,true), honest=election(rows);
    el('lab').innerHTML=`<div class="result">Published scores · A 10, B 13, C 6, D 1<br>Runoff · B ${faulty.runoff[0]}, A ${faulty.runoff[1]}<br>Reported winner · B</div>
    <p>Three preferences for three ballots. Does this establish that the devices compared the scores correctly?</p>
    ${detail('Reveal the private replay',`Voter 1 gave A five points and B four. The simulated device recorded B over A instead. Restoring the preference changes the runoff to A ${honest.runoff[1]}, B ${honest.runoff[0]}. A wins even though the score totals stay fixed.`)}
    <a href="${repo}scenarios/S6c.toml">Inspect the faulty S6c example</a>`;
  }
  if(i===12)activity(slider('m','Score',3),()=>{
    const m=num('m');
    show(`<div class="result">Same helper, nonce 7, modulus 23<br>
    Tutorial · 4<sup>${m}</sup> × 18⁷ → ${pair(encodePair(m,7,tiny))}<br>
    ElectionGuard form · 18<sup>${m}</sup> × 18⁷ → ${pair(encodePair(m,7,tiny,true))}</div>
    <p>For this comparison only, both examples use the same nonce. The arrow shows the full pair, including the helper 4⁷ mod 23.</p>
    <a href="${repo}FSD.md#r3">Study the ElectionGuard appendix</a>`);
  });
}
const resources=[
 ['Try the two-number lab','he.html'],['Watch powers on a dial',lab+'#powers'],
 ['Explore nonces',repo+'LESSONS.md#l-02'],['Shuffle an encrypted sum',lab+'#bulletin'],
 ['Practice with 14 exercises','wrap-around.html#exercises'],['Try a full turn',lab+'#powers'],
 ['Review modular division','wrap-around.html'],['See all eleven values',repo+'LESSONS.md#l-10'],
 ['Check the three contributions',repo+'FSD.md#lesson-4'],['Learn STAR from the beginning','https://masiarek.github.io/star-voting-library/01_STAR/01_Learn/STAR_start_here.html'],
 ['Try the identical totals puzzle',repo+'FSD.md#lesson-5'],['What does an audit establish?',repo+'LESSONS.md#l-15'],['Explore the ElectionGuard fixture',repo+'scenarios/S2-EG.toml']
];
const basics=[
 ['Multiplication','What is 4 × 3?','Four groups of three give 3 + 3 + 3 + 3 = 12.','Count repeated groups','https://www.mathsisfun.com/numbers/multiplication.html'],
 ['Remainder','What is left after grouping 29 things into twelves?','Two full groups use 24. Five are left. Write 29 mod 12 = 5.','Practice division with remainders','https://www.mathsisfun.com/numbers/division-remainder.html'],
 ['Powers','Does 4³ mean 4 × 3?','No. The little 3 tells us how many copies of 4 to multiply. 4 × 4 × 4 = 64. The exponent 0 gives 1 here.','Explore exponents','https://www.mathsisfun.com/exponent.html'],
 ['Modular arithmetic','Where does 64 land on a clock with 23 slots?','64 = 2 × 23 + 18. Discard the full turns. The remainder is 18. Check that it is smaller than 23.','Try a modulo calculator','https://www.mathsisfun.com/numbers/modulo.html'],
 ['Prime numbers','Why is 23 prime but 21 composite?','Only 1 and 23 divide 23 exactly. By contrast, 21 = 3 × 7.','Try a prime number chart','https://www.mathsisfun.com/prime_numbers.html'],
 ['Common divisors','What is the largest number dividing both 6 and 12?','It is 6. This is the greatest common divisor, also called the greatest common factor. To undo multiplication on a clock the multiplier and clock size must share only the factor 1.','Find common factors','https://www.mathsisfun.com/greatest-common-factor.html']
];
function refresher(k){
  const [name,q,why,label,url]=basics[k];
  return detail(name+' · '+q,`<p>${why}</p><a href="${url}" target="_blank" rel="noopener">${label} · Math Is Fun ↗</a>`);
}
function guide(){
  return `<header><small>Optional · Before you start</small><h1>What do I need to know?</h1>
    <p>If you can add and multiply small numbers, you can start. Bring a calculator if you like. The first activity does the arithmetic for you.</p>
    <a href="#0">Skip to two hidden numbers →</a></header>
    <section><h2>Try three quick questions</h2><p>Answer in your head, then open each question to check. The links go to free illustrated practice on Math Is Fun.</p>
    ${[0,1,2].map(refresher).join('')}</section>
    <section><h2>When you want to know why</h2>${[3,4,5].map(refresher).join('')}
    <p><a href="division.html">Division and congruence</a> · <a href="stepping-stones.html">Cryptography basics</a></p>
    <p><a href="capacity-limits.html#calculator">Ballot capacity calculator</a> · <a href="star-tutorial.html#try">Interactive STAR tutorial</a></p>
    <p><a href="#6">How do I undo a mask?</a> Try the inverse slider.</p>
    <p><a href="#7">How do I find the original exponent?</a> Step through the lookup.</p>
    <p><a href="wrap-around.html#exercises">14 worked exercises</a> · <a href="explorer.html#powers">Interactive clock</a></p></section>
    <section><h2>Three habits that help</h2><ol>
    <li>Write down one prediction before you move a slider.</li>
    <li>Change just one input. Circle what stayed the same.</li>
    <li>Check a remainder by rebuilding the original number. For example, 2 × 23 + 18 = 64.</li></ol>
    <p>Use the glossary at any time. Try looking up “mask” or a single letter such as “q”.</p>
    <a class="go" href="#0">Ready to start →</a></section>`;
}
function render(){
  const hash=location.hash.slice(1);
  const i=/^(?:[0-9]|1[0-2])$/.test(hash)?Number(hash):null;
  if(mobile())el('outline').open=false;
  progress();
  const page=el('page');
  if(hash==='basics'){
    document.title='Math warm-up · STAR Toy';
    page.innerHTML=guide();
  }else if(i===null){
    document.title='Learn encrypted addition · STAR Toy';
    page.innerHTML=`<header><small>Start here · No voting knowledge needed</small><h1>Can you add two hidden numbers?</h1>
      <p>Start with 2 and 3. Follow them through a counter that never needs to see either number. Four short lessons take you from sealed inputs to the answer, 5.</p>
      <a class="go" href="#0">Begin with two numbers →</a><p><a href="#basics">What do I need to know?</a></p> ${done.size||last?`<p><a href="#${last}">Return to ${lessons[last][0]}</a></p>`:''}</header>
      ${tracks.map((track,k)=>`<section><h2>${track}</h2>${lessons.map((_,j)=>Math.min(2,Math.floor(j/4))===k?`<p>${link(j)}</p>`:'').join('')}</section>`).join('')}`;
  }else{
    last=i;save();
    const review=[[0],[2],[1,3],[2,3],[4],[2,3],[5],[2]][i];
    const [title,question,intro,task,quiz,options,why,correct,tip]=lessons[i];
    document.title=title+' · STAR Toy';
    page.innerHTML=`<header><small>${i<4?'Basics · '+(i+1)+' of 4':i<8?'Optional math':'Optional application'}</small>
      <h1>${question}</h1><p>${intro}</p></header>
      <section><h2>Try it yourself</h2><p>${task}</p><div id="lab"></div>
      <p class="tip"><b>Remember</b> · ${tip}</p><a href="${resources[i][1]}">${resources[i][0]} →</a></section>
      ${review?`<details class="refresher"><summary>Need a math refresher?</summary>${review.map(refresher).join('')}<a href="#basics">All math resources →</a></details>`:''}
      <section><h2>Check your understanding</h2><p>${quiz}</p>
      <div class="answers">${options.map(text=>`<button aria-pressed="false">${text}</button>`).join('')}</div>
      <p id="feedback" aria-live="polite"></p></section>
      ${i===3?'<section><h2>You can stop here.</h2><p>You have followed a hidden sum from input to answer. For another challenge, try 1 + 4 with the same masks. Can the counter tell which inputs made the total from the combined pair alone?</p><a href="#9">Try voting next →</a></section>':''}
      <div class="actions"><a href="#${i?i-1:'course'}">← ${i?'Previous':'All lessons'}</a><a class="go" href="#${i===12?'course':i+1}">${i===3?'Optional math':i===12?'Course map':'Next'} →</a></div>`;
    if(i<4)numbers(i);else if(i<8)mathematics(i);else applications(i);
    const buttons=page.querySelectorAll('.answers button');
    buttons.forEach((b,j)=>b.onclick=()=>{
      buttons.forEach(a=>a.setAttribute('aria-pressed',a===b));
      if(j===correct){done.add(i);save();progress()}
      el('feedback').textContent=(j===correct?'Correct. ':'Try again. ')+why;
    });
  }
  page.focus({preventScroll:true});
  window.scrollTo(0,0);
}
window.addEventListener('hashchange',render);
render();
