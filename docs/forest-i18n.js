/* Shared interface strings for the planting page. */
const FOREST_MESSAGES={
  zh:{title:'Forest · 我的森林',language:'语言',editor:'森林编辑器',openEditor:'打开森林编辑器',theme:'切换主题',treeSkin:'圣诞树木外观',treeSkinShort:'圣诞外观',choose:'选择树种',change:'更换树种',start:'开始种植',harvest:'收获完成',remaining:'专注中 · 剩余',anim:'动画树',all:'全部',fav:'收藏',close:'关闭',clearSearch:'清空搜索',search:'搜索树种名称',preview:'预览',confirm:'确认选择',duration:'专注 {n} 分钟',favorite:'收藏',favorited:'已收藏',unfavorite:'取消收藏',animated:'含帧动画',static:'静态生长图',stages:'{n} 个生长阶段',badge:'动画',noMatch:'没有匹配的收藏树种',noFavorites:'还没有收藏。去“全部”选一棵树，点击“☆ 收藏”。',saveError:'浏览器未能保存收藏，本次打开仍可使用',harvested:'树木已收获 · 可以种新树了',fast:'演示加速 ×120',normal:'恢复真实速度 ×1',themeChanged:'已切换主题：{name}',snow:'雪',missing:'暂无此树种图片',tree:'树',ground:'地面装饰',ball:'球背景',synced:'自动同步中 · {n} 个树种',pending:'发现数据更新 · 本轮种植结束后同步',syncError:'同步暂不可用 · 保留当前数据，稍后自动重试'},
  en:{title:'Forest · My forest',language:'Language',editor:'Forest editor',openEditor:'Open forest editor',theme:'Choose theme',treeSkin:'Christmas tree appearance',treeSkinShort:'Christmas',choose:'Choose a tree',change:'Change tree',start:'Start planting',harvest:'Harvest',remaining:'Focusing · Remaining',anim:'Animated',all:'All',fav:'Favorites',close:'Close',clearSearch:'Clear search',search:'Search trees',preview:'Preview',confirm:'Confirm selection',duration:'Focus for {n} min',favorite:'Favorite',favorited:'Saved',unfavorite:'Remove favorite',animated:'Animated growth',static:'Static growth images',stages:'{n} growth stages',badge:'Animated',noMatch:'No matching favorites',noFavorites:'No favorites yet. Choose a tree in “All” and click “☆ Favorite”.',saveError:'Favorites could not be saved; they remain available for this session',harvested:'Tree harvested · Ready to plant again',fast:'Demo speed ×120',normal:'Real-time speed ×1',themeChanged:'Theme changed: {name}',snow:'Snow',missing:'No image available for this tree',tree:'Tree',ground:'Ground decoration',ball:'Tree backdrop',synced:'Auto-sync active · {n} trees',pending:'Update available · Will sync after this planting session',syncError:'Sync unavailable · Keeping current data and retrying later'},
  fr:{title:'Forest · Ma forêt',language:'Langue',editor:'Éditeur de forêt',openEditor:'Ouvrir l’éditeur de forêt',theme:'Choisir un thème',treeSkin:'Apparence de Noël des arbres',treeSkinShort:'Noël',choose:'Choisir un arbre',change:'Changer d’arbre',start:'Planter',harvest:'Récolter',remaining:'Concentration · Temps restant',anim:'Animés',all:'Tous',fav:'Favoris',close:'Fermer',clearSearch:'Effacer la recherche',search:'Rechercher un arbre',preview:'Aperçu',confirm:'Confirmer le choix',duration:'Concentration : {n} min',favorite:'Ajouter aux favoris',favorited:'En favoris',unfavorite:'Retirer des favoris',animated:'Croissance animée',static:'Images de croissance',stages:'{n} stades de croissance',badge:'Animé',noMatch:'Aucun favori correspondant',noFavorites:'Aucun favori. Choisissez un arbre dans « Tous » et ajoutez-le aux favoris.',saveError:'Impossible d’enregistrer les favoris ; ils restent disponibles pendant cette session',harvested:'Arbre récolté · Vous pouvez planter à nouveau',fast:'Vitesse de démonstration ×120',normal:'Vitesse réelle ×1',themeChanged:'Thème choisi : {name}',snow:'Neige',missing:'Aucune image disponible pour cet arbre',tree:'Arbre',ground:'Décor du sol',ball:'Arrière-plan de l’arbre',synced:'Synchronisation active · {n} arbres',pending:'Mise à jour disponible · Synchronisation après cette plantation',syncError:'Synchronisation indisponible · Données conservées, nouvel essai ultérieur'}
};
let forestLanguage='zh';
function readForestLanguage(){try{const saved=localStorage.getItem('forest-language');return Object.hasOwn(FOREST_MESSAGES,saved)?saved:'zh';}catch(error){return forestLanguage;}}
forestLanguage=readForestLanguage();
function tr(key,values={}){return (FOREST_MESSAGES[forestLanguage][key]||FOREST_MESSAGES.zh[key]||key).replace(/\{(\w+)\}/g,(_,name)=>String(values[name]??''));}
function treeText(id,field='name'){
  const meta=TREE_METADATA[id]||{},row=TREES.find(t=>t[0]===id);
  const suffix={zh:'ZH',en:'EN',fr:'FR'}[forestLanguage];
  const localized=meta[field+suffix]||meta[field+'EN']||meta[field+'ZH'];
  if(localized||field!=='name')return localized||'';
  // Older catalogs may already contain a generated Chinese placeholder.
  const legacyName=row?.[2]||row?.[1];
  if(legacyName&&legacyName!==`树 #${id}`)return legacyName;
  return `${tr('tree')} ${forestLanguage==='fr'?'nº ':'#'}${id}`;
}
function localizedThemeText(theme){
  const texts=theme.texts||theme.plant?.texts||{};
  const text=texts[forestLanguage]||texts.en||texts.zh;
  return text?[text.name,text.sub]:[theme.name,theme.sub??theme.description??''];
}
function themeText(key){return localizedThemeText(THEMES[key]);}
function applyLanguage(){
  document.documentElement.lang=forestLanguage==='zh'?'zh-CN':forestLanguage;
  document.title=tr('title');
  const texts={'#btn-menu span':'editor','.tree-choice-hint':'change','#btn-start':'start','#btn-harvest':'harvest','#grow-label':'remaining','[data-tab="all"]':'all','[data-tab="fav"]':'fav','#btn-confirm span':'confirm','#sheet-title':'theme'};
  for(const [selector,key] of Object.entries(texts))document.querySelector(selector).textContent=tr(key)+(key==='editor'?' ←':'');
  const labels={'language-select':'language','btn-menu':'editor','btn-theme':'theme','btn-tree-skin':'treeSkin','btn-plant':'choose','species-sheet':'choose','theme-sheet':'theme','btn-close-sheet':'close','btn-close-theme':'close','search-input':'search','search-clear':'clearSearch'};
  for(const [id,key] of Object.entries(labels))$(id).setAttribute('aria-label',tr(key));
  $('btn-menu').title=tr('openEditor');$('btn-tree-skin').title=tr('treeSkin');$('search-input').placeholder=tr('search');
  for(const [id,key] of Object.entries({'tree-img':'tree','preview-img':'preview','ball-ground':'ground','ball-bg-img':'ball'}))$(id).alt=tr(key);
  $('language-select').value=forestLanguage;
  document.querySelector('.plant-duration').textContent=tr('duration',{n:ST.dur});
  updateSkinButtons();setTreeVisual(false);renderThemeGrid();renderGrid();updatePreview(ST.selTree);
}
