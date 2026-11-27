// Pinyin search is enabled only for the Chinese interface. Cache by name so
// repeated filtering and newly synchronized tree data both work offline.
const forestPinyinCache=new Map();
function matchesForestPinyin(name,query){
  const keyword=query.toLowerCase().replace(/[\s'’-]+/g,'');
  if(!keyword||!/^[a-z]+$/.test(keyword)||!name)return false;
  if(!forestPinyinCache.has(name)){
    const syllables=pinyinPro.pinyin(name,{toneType:'none',type:'array'});
    const clean=value=>value.toLowerCase().replace(/[^a-z0-9]/g,'');
    forestPinyinCache.set(name,[clean(syllables.join('')),clean(syllables.map(part=>part[0]||'').join(''))]);
  }
  return forestPinyinCache.get(name).some(value=>value.includes(keyword));
}
