// Run with Node.js 18+ using node digest.cjs < issue.json > issue.html
const escapeHTML = value => String(value).replace(/[&<>"']/g, c =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);

function render({title, points, quiz}) {
  const e = escapeHTML;
  if (!title || !points?.length || !Array.isArray(quiz)) throw Error('Incomplete issue');
  const seen = new Set();
  const facts = points.map(([topic, fact, source, url]) => {
    if (!topic || !fact || !source || !/^https:\/\/[^\s/]+\//i.test(url) || seen.has(fact))
      throw Error('Missing source, invalid link or duplicate fact');
    seen.add(fact);
    return '<li style="margin-bottom:14px"><b>'+e(topic)+'</b> · '+e(fact)+
      ' <a href="'+e(url)+'">'+e(source)+'</a></li>';
  });
  const answers = [];
  const questions = quiz.map(([question, options, correct], i) => {
    if (!question || options.length !== 4 || new Set(options).size !== 4 || !options.includes(correct))
      throw Error('Invalid question '+(i+1));
    answers.push((i+1)+'. '+ 'ABCD'[options.indexOf(correct)]+' — '+e(correct));
    return '<li style="margin-bottom:12px">'+e(question)+'<br>'+
      options.map((x,j) => 'ABCD'[j]+') '+e(x)).join(' &nbsp; ')+'</li>';
  });
  return '<div style="max-width:620px;margin:auto;font:16px/1.55 Arial;color:#162b40">'+
    '<b style="color:#00685b">SSC CGL · GENERAL AWARENESS</b><h2>'+e(title)+'</h2><ol>'+
    facts.join('')+'</ol>'+(questions.length ? '<h3>Quick quiz</h3><ol>'+questions.join('')+
    '</ol><hr><h3>Answer key</h3>'+answers.join('<br>') : '')+'</div>';
}
module.exports = render;
if (require.main === module) {
  console.log(render(JSON.parse(require('node:fs').readFileSync(0,'utf8'))));
}

