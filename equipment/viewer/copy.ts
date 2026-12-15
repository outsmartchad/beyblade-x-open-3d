const locales = ["en", "zh-Hant", "zh-Hans", "yue"];
const words: Record<string, string[]> = {
  aim: ["Aim", "方向", "方向", "方向"],
  bank: ["Bank", "外圈", "外圈", "向外"],
  inside: ["Inside", "內圈", "内圈", "向內"],
  drop: ["Drop", "直落", "直落", "直落"],
  archive: ["3D Archive", "3D 圖鑑", "3D 图鉴", "3D 圖鑑"],
  studio: ["Combo Studio", "組裝工房", "组装工房", "組裝工房"],
  library: ["Equipment library", "裝備圖鑑", "装备图鉴", "裝備圖鑑"],
  browse: ["All equipment", "全部裝備", "全部装备", "所有裝備"],
  all: ["All", "全部", "全部", "全部"],
  stadium: ["Stadiums", "對戰盤", "对战盘", "對戰盤"],
  launcher: ["Launchers", "發射器", "发射器", "發射器"],
  case: ["Cases", "收納盒", "收纳盒", "收納盒"],
  grip: ["Grips", "握把", "握把", "握把"],
  pass: ["Pass", "通行證", "通行证", "通行證"],
  sticker: ["Stickers", "貼紙", "贴纸", "貼紙"],
  category: ["Category", "類別", "类别", "類別"],
  search: [
    "Name or product code",
    "搜尋名稱或型號",
    "搜索名称或型号",
    "搵名稱或者型號",
  ],
  more: ["Show more", "顯示更多", "显示更多", "睇多啲"],
  empty: [
    "No matching equipment. Try another name or code.",
    "沒有符合的裝備，請試試其他名稱或型號。",
    "没有符合的装备，请试试其他名称或型号。",
    "搵唔到，試吓另一個名或者型號。",
  ],
  share: [
    "Copy a link to this setup",
    "複製設定連結",
    "复制设置链接",
    "複製呢個設定嘅連結",
  ],
  loading: ["Loading 3D", "正在載入 3D", "正在加载 3D", "載入 3D 中"],
  retry: ["Retry 3D", "重新載入 3D", "重新加载 3D", "再試一次"],
  rotate: [
    "Drag to rotate. Pinch to zoom. Keyboard arrows orbit.",
    "拖曳旋轉，雙指縮放，方向鍵轉換視角。",
    "拖动旋转，双指缩放，方向键切换视角。",
    "拖動旋轉，雙指縮放，方向掣轉視角。",
  ],
  zoomIn: ["Zoom in", "放大", "放大", "放大"],
  zoomOut: ["Zoom out", "縮小", "缩小", "縮細"],
  resetCam: ["Reset camera", "重設視角", "重置视角", "重設視角"],
  above: ["Top view", "俯視", "俯视", "由上睇"],
  elapsed: ["Time", "時間", "时间", "時間"],
  rail: ["Rail contacts", "軌道接觸", "轨道接触", "撞軌次數"],
  hits: ["Collisions", "碰撞次數", "碰撞次数", "互撞次數"],
  files: ["Downloads", "下載", "下载", "下載"],
  combo: ["Combo", "組合", "组合", "組合"],
  edit: ["View in Studio", "在工房檢視", "在工房查看", "去工房睇"],
  second: ["Second top", "第二顆陀螺", "第二颗陀螺", "第二隻陀螺"],
  solo: ["Solo launch", "單獨發射", "单独发射", "單獨發射"],
  power: ["Launch speed", "發射轉速", "发射转速", "發射轉速"],
  tilt: ["Launch tilt", "發射角度", "发射角度", "發射角度"],
  rate: ["Playback speed", "播放速度", "播放速度", "播放速度"],
  trail: ["Trail", "軌跡", "轨迹", "軌跡"],
  cover: ["Cover", "上蓋", "上盖", "上蓋"],
  launch: ["Launch", "發射", "发射", "發射"],
  reset: ["Reset launch", "重設發射", "重置发射", "重設發射"],
  resume: ["Resume", "繼續", "继续", "繼續"],
  pause: ["Pause", "暫停", "暂停", "暫停"],
  again: ["Launch again", "重新發射", "重新发射", "再發射"],
  paused: ["Paused", "暫停", "暂停", "暫停"],
  ready: ["Ready", "準備就緒", "准备就绪", "準備好"],
  spinning: ["Spinning", "旋轉中", "旋转中", "旋轉中"],
  outside: ["Out", "出界", "出界", "出界"],
  stopped: ["Stopped", "停止旋轉", "停止旋转", "停轉"],
  over: ["Over zone", "場外區", "场外区", "場外區"],
  xtreme: ["Xtreme zone", "極限區", "极限区", "極限區"],
  ended: ["Finished", "完成", "完成", "完成"],
  estimate: [
    "Estimated physics. No match predictions.",
    "物理參數為估算值，無法預測戰果。",
    "物理参数为估算值，无法预测赛果。",
    "物理數值係估算，唔可以預測賽果。",
  ],
  how: ["How it works", "模擬原理", "模拟原理", "點樣模擬"],
  credit: [
    "Credit 321GoShoot Open 3D, link the license and note your changes.",
    "請註明 321GoShoot Open 3D、附上授權連結並標示修改。",
    "请注明 321GoShoot Open 3D、附上许可链接并标明修改。",
    "請註明 321GoShoot Open 3D、附上授權連結同改動。",
  ],
  source: ["Model source ↗", "模型來源 ↗", "模型来源 ↗", "模型來源 ↗"],
  ask: [
    "Use with an agent",
    "透過 AI 代理下載",
    "通过 AI 智能体下载",
    "用 AI 助手下載",
  ],
  back: ["Back to viewer ↑", "返回檢視器 ↑", "返回查看器 ↑", "返上去睇 ↑"],
  physics: ["How it spins", "旋轉原理", "旋转原理", "點樣轉"],
  model: [
    "The tip meets a floor made of 11,280 triangles. The solver updates gravity, friction and contact forces 960 times each second. Rail contact can turn spin into forward motion.",
    "盤面由 11,280 個三角形組成。每秒計算 960 次重力、摩擦與接觸力。陀螺咬合軌道時，旋轉能量可轉為前進動力。",
    "盘面由 11,280 个三角形组成。每秒计算 960 次重力、摩擦与接触力。陀螺啮合轨道时，旋转能量可转为前进动力。",
    "軸心踩住由 11,280 個三角形組成嘅盤面。每秒計 960 次重力、摩擦同接觸力。陀螺咬住條軌時，旋轉嘅能量可以帶動陀螺向前。",
  ],
  limits: ["What is approximate", "模擬限制", "模拟限制", "模擬限制"],
  caveat: [
    "Dimensions, mass and friction are estimates. Hiding the cover only changes the view. Double has a fixed centre. The Drop upper deck and Sneak tunnels are visual only. A run ends at an exit or spin stop.",
    "尺寸、重量與摩擦力皆為估算。隱藏上蓋只改變畫面。Double 中心固定，Drop 上層與 Sneak 隧道只供展示。出界或停轉即結束。",
    "尺寸、重量与摩擦力均为估算。隐藏上盖只改变画面。Double 中心固定，Drop 上层与 Sneak 隧道仅供展示。出界或停转即结束。",
    "尺寸、重量同摩擦力都係估算。收埋上蓋只會改變畫面。Double 中心固定，Drop 上層同 Sneak 隧道只供展示。出界或者停轉就會結束。",
  ],
  open: ["Build on it", "一起開發", "一起开发", "一齊開發"],
  license: [
    "The models and court profiles are free under CC BY 4.0. The code uses the MIT license. Bring a measured launch or a missing edition to the project.",
    "模型及對戰盤資料採用 CC BY 4.0，程式碼採用 MIT 授權。歡迎提供實測數據或補充缺少的版本。",
    "模型及对战盘数据使用 CC BY 4.0，代码使用 MIT 许可。欢迎提供实测数据或补充缺少的版本。",
    "模型同對戰盤資料用 CC BY 4.0，程式碼用 MIT 授權。歡迎分享實測數據或者補返未有嘅版本。",
  ],
  licenses: ["Licenses", "授權條款", "许可条款", "授權條款"],
  close: ["Close", "關閉", "关闭", "關閉"],
  install: [
    "Get desktop bundle",
    "下載桌面套件",
    "下载桌面套件",
    "下載桌面套件",
  ],
  installHelp: [
    "Open the unsigned bundle in an MCP client or configure Node.js 20.11+. Search and simulation work offline. Files download only when requested.",
    "以 MCP 用戶端開啟未簽署的套件，或設定 Node.js 20.11 以上版本。可離線搜尋及模擬，只有要求時才會下載。",
    "使用 MCP 客户端打开未签名的包，或配置 Node.js 20.11 以上版本。可离线搜索及模拟，仅按要求下载。",
    "用 MCP 客戶端開啟未簽署嘅套件，或者設定 Node.js 20.11 或以上版本。可以離線搜尋同模擬，要求先會下載。",
  ],
  setup: ["Setup ↗", "設定教學 ↗", "配置指南 ↗", "設定教學 ↗"],
  copy: ["Copy prompt", "複製提示詞", "复制提示词", "複製指令"],
  copied: ["Copied", "已複製", "已复制", "複製咗"],
  browser: ["Web & games", "網頁與遊戲", "网页与游戏", "網頁同遊戲"],
  apple: ["Apple AR", "Apple AR", "Apple AR", "Apple AR"],
  court: ["Court profile", "盤面資料", "盘面数据", "盤面資料"],
  dim: ["Size (est.)", "估算尺寸", "估算尺寸", "估算尺寸"],
  tri: ["Triangles", "三角形", "三角形", "三角形"],
  palette: ["Finish", "配色", "配色", "配色"],
  announced: ["Announced", "已發表", "已公布", "已公布"],
  checking: [
    "Verifying SHA-256…",
    "正在驗證 SHA-256…",
    "正在验证 SHA-256…",
    "驗證 SHA-256 中…",
  ],
  saved: [
    "SHA-256 verified. Download started.",
    "已驗證 SHA-256，開始下載。",
    "已验证 SHA-256，开始下载。",
    "已驗證 SHA-256，開始下載。",
  ],
  fail: [
    "Could not verify the file. Try again or check GitHub.",
    "無法驗證檔案，請重試或查看 GitHub。",
    "无法验证文件，请重试或查看 GitHub。",
    "驗證唔到，請再試或者去 GitHub 睇。",
  ],
  offline: [
    "3D unavailable. Downloads still work.",
    "暫時無法顯示 3D，仍可下載模型。",
    "暂时无法显示 3D，仍可下载模型。",
    "暫時開唔到 3D，仍然可以下載。",
  ],
};
export function detect() {
  let saved;
  try {
    saved = localStorage.getItem("lang");
  } catch {}
  for (const l of [new URLSearchParams(location.search).get("lang"), saved])
    if (l && locales.includes(l)) return l;
  return /^yue/i.test(navigator.language)
    ? "yue"
    : /^zh/i.test(navigator.language)
      ? /hans|cn|sg/i.test(navigator.language)
        ? "zh-Hans"
        : "zh-Hant"
      : "en";
}
export let lang = detect();
export function setLocale(locale: string) {
  if (!locales.includes(locale)) return;
  lang = locale;
  document.documentElement.lang = lang;
  try {
    localStorage.setItem("lang", lang);
  } catch {}
}
export const t = (key: string) => words[key]?.[locales.indexOf(lang)] ?? key;
