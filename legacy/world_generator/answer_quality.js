/* Conservative, shared offline exercise rules. Never mark a typo as correct. */
window.AnswerQuality=(()=>{
 const norm=s=>String(s||'').toLowerCase().normalize('NFC').trim().replace(/[.,!?;:\s]+/g,' ').trim();
 const stem=s=>norm(s).replace(/^(de|het|een) /,'');
 function dist(a,b){if(Math.abs(a.length-b.length)>2)return 3;let row=Array.from({length:b.length+1},(_,i)=>i);for(let i=0;i<a.length;i++){let next=[i+1];for(let j=0;j<b.length;j++)next.push(Math.min(next[j]+1,row[j+1]+1,row[j]+(a[i]!==b[j]?1:0)));row=next;}return row[b.length];}
 function grade(value,answers,articles=false){const n=norm(value),list=answers.map(norm).filter(Boolean);if(!n)return 'empty';if(list.includes(n))return 'correct';if(/^(de|het) /.test(n)&&list.some(s=>/^(de|het) /.test(s)&&stem(n)===stem(s)))return 'wrong_article';if(articles&&!/^(de|het|een) /.test(n)&&list.some(s=>stem(s)===n))return 'correct';const candidates=articles&&!/^(de|het|een) /.test(n)?[...list,...list.map(stem)]:list;if(candidates.some(s=>dist(n,s)<=(s.length<7?1:2)))return 'typo';return 'incorrect';}
 return {grade,norm};})();
