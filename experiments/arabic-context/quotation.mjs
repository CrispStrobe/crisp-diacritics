// Orthographic cues, not verification of the identity of a quotation.
// Reject an ambiguous line rather than extending a quote across a boundary.
const pairs = new Map([["{","}"],["﴿","﴾"],["«","»"],["“","”"],['"','"']]);
const closers = new Set(pairs.values());
export function quoteRanges(line, keepPrefix=false) {
  const ranges=[], stack=[];
  for (const {0:c,index} of line.matchAll(/[{}﴿﴾«»“”"]/gu)) {
    if (stack.length && stack.at(-1).end===c) {
      const open=stack.pop();
      if (!stack.length) ranges.push({...open,stop:index});
    } else if (pairs.has(c)) {
      stack.push({start:index,end:pairs.get(c),kind:c==="{"||c==="﴿"?"verse":"speech"});
    } else if (closers.has(c)) return keepPrefix?ranges:null;
  }
  return stack.length && !keepPrefix ? null : ranges;
}

export function quotationKind(ranges,start) {
  if (!ranges) return "ambiguous";
  // Only outermost pairs are recorded. Their closing offsets are ordered.
  let lo=0, hi=ranges.length;
  while (lo<hi) {
    const mid=Math.floor((lo+hi)/2);
    if (ranges[mid].stop<=start) lo=mid+1;
    else hi=mid;
  }
  return lo<ranges.length && ranges[lo].start<start ? ranges[lo].kind : "outside";
}

export function chooseReading(kind,article,kitab,policy) {
  if (policy!=="verse" && policy!=="all") throw Error("Unknown quotation policy");
  return kind==="verse" || (kind==="speech" && policy==="all") ? kitab : article;
}

// Reader groups are ordered and cannot span a delimiter or a line break.
// Classify once per line, then shape each font's groups in one batch.
export function quotationLabels(source,groups,prose,kitab,policy="all") {
  const routed=new Set();
  const lines=source.matchAll(/[^\r\n\v\f\u0085\u2028\u2029]+/gu);
  let line,ranges;
  for (const group of groups) {
    const start=group[0].start;
    while (!line || start>=line.index+line[0].length) {
      line=lines.next().value;
      if (!line) throw Error("Reader offsets");
      ranges=undefined;
    }
    ranges ??= {value:quoteRanges(line[0])};
    const kind=quotationKind(ranges.value,start-line.index);
    if (chooseReading(kind,false,true,policy)) routed.add(group);
  }
  const labels=new Map();
  for (const [select,predict] of [[false,prose],[true,kitab]]) {
    const batch=groups.filter(group=>routed.has(group)===select);
    if (!batch.length) continue;
    const predictions=predict(batch);
    let offset=0;
    for (const group of batch) {
      labels.set(group,predictions.slice(offset,offset+group.length));
      offset+=group.length;
    }
    if (offset!==predictions.length) throw Error("Quotation alignment");
  }
  return {routed,labels:groups.flatMap(group=>labels.get(group))};
}
