var WidgetMetadata = {
  id: "kubb.tv.ondemand",
  title: "酷播 (kubb.tv)",
  description: "按需访问 kubb.tv（原爱壹帆）的 Forward 模块，零后台扫描，直连播放",
  author: "Luke",
  site: "https://www.kubb.tv",
  version: "1.0.0",
  requiredVersion: "0.0.1",
  detailCacheDuration: 300,
  modules: [
    {
      id: "loadCategory",
      title: "频道分类",
      description: "按频道和排序按需浏览酷播影视",
      requiresWebView: false,
      functionName: "loadCategory",
      sectionMode: false,
      cacheDuration: 600,
      params: [
        {
          name: "cid",
          title: "频道",
          type: "enumeration",
          value: "0,1,4",
          enumOptions: [
            { title: "电视剧", value: "0,1,4" },
            { title: "电影", value: "0,1,3" },
            { title: "综艺", value: "0,1,5" },
            { title: "动漫", value: "0,1,6" },
            { title: "短剧", value: "0,1,8" },
            { title: "纪录片", value: "0,1,7" },
            { title: "体育", value: "0,1,95" },
          ],
        },
        {
          name: "orderby",
          title: "排序",
          type: "enumeration",
          value: "1",
          enumOptions: [
            { title: "最近更新", value: "1" },
            { title: "最新上线", value: "0" },
            { title: "最热", value: "2" },
            { title: "评分", value: "3" },
          ],
        },
        {
          name: "page",
          title: "页码",
          type: "page",
        },
      ],
    },
    {
      id: "loadRank",
      title: "热播榜",
      description: "按频道查看周榜、月榜、年榜",
      requiresWebView: false,
      functionName: "loadRank",
      sectionMode: false,
      cacheDuration: 1800,
      params: [
        {
          name: "cid",
          title: "频道",
          type: "enumeration",
          value: "0,1,4",
          enumOptions: [
            { title: "电视剧", value: "0,1,4" },
            { title: "电影", value: "0,1,3" },
            { title: "综艺", value: "0,1,5" },
            { title: "动漫", value: "0,1,6" },
          ],
        },
        {
          name: "period",
          title: "榜单",
          type: "enumeration",
          value: "week",
          enumOptions: [
            { title: "周榜", value: "week" },
            { title: "月榜", value: "month" },
            { title: "年榜", value: "year" },
          ],
        },
      ],
    },
    {
      id: "searchModule",
      title: "搜索影视",
      description: "按关键词实时搜索酷播",
      requiresWebView: false,
      functionName: "search",
      sectionMode: false,
      cacheDuration: 300,
      params: [
        {
          name: "keyword",
          title: "关键词",
          type: "input",
          description: "输入中文或英文片名",
          value: "",
        },
        {
          name: "page",
          title: "页码",
          type: "page",
        },
      ],
    },
    {
      id: "loadResource",
      title: "播放线路",
      description: "起播时实时解析 HLS 播放地址",
      functionName: "loadResource",
      type: "stream",
      cacheDuration: 0,
      params: [],
    },
  ],
  search: {
    title: "搜索酷播",
    functionName: "search",
    params: [
      {
        name: "keyword",
        title: "关键词",
        type: "input",
        description: "输入片名",
        value: "",
      },
      {
        name: "page",
        title: "页码",
        type: "page",
      },
    ],
  },
};

var HOST_M10 = "https://m10.kubb.tv";
var HOST_RANK = "https://rankv21.kubb.tv";
var IMG_BASE = "https://static.kubb.tv";
var BROWSER_UA =
  "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36";

var PLAY_HEADERS = {
  "User-Agent": BROWSER_UA,
  Referer: "https://www.kubb.tv/",
};

var FALLBACK_KEYS = [
  "version001",
  "vers1on001",
  "vers1on00i",
  "bersion001",
  "vcrsion001",
  "versi0n001",
  "versio_001",
  "version0o1",
];

// Pure JS UTF-8 encoder (compatible with all JavaScriptCore versions)
function utf8Bytes(str) {
  var encoded = encodeURIComponent(str);
  var bytes = [];
  for (var i = 0; i < encoded.length; i++) {
    if (encoded[i] === "%") {
      bytes.push(parseInt(encoded.slice(i + 1, i + 3), 16));
      i += 2;
    } else {
      bytes.push(encoded.charCodeAt(i));
    }
  }
  return bytes;
}

// Pure JS MD5
function md5(input) {
  var msg = utf8Bytes(input);

  function rl(x, c) {
    return (x << c) | (x >>> (32 - c));
  }
  function add(a, b) {
    return (a + b) & 0xffffffff;
  }
  function cmn(q, a, b, x, s, t) {
    return add(rl(add(add(a, q), add(x, t)), s), b);
  }
  function FF(a, b, c, d, x, s, t) {
    return cmn((b & c) | (~b & d), a, b, x, s, t);
  }
  function GG(a, b, c, d, x, s, t) {
    return cmn((b & d) | (c & ~d), a, b, x, s, t);
  }
  function HH(a, b, c, d, x, s, t) {
    return cmn(b ^ c ^ d, a, b, x, s, t);
  }
  function II(a, b, c, d, x, s, t) {
    return cmn(c ^ (b | ~d), a, b, x, s, t);
  }

  var bitLen = msg.length * 8;
  var withPad = msg.slice();
  withPad.push(0x80);
  while (withPad.length % 64 !== 56) withPad.push(0);
  for (var i = 0; i < 8; i++) {
    withPad.push(Math.floor(bitLen / Math.pow(2, 8 * i)) & 0xff);
  }

  var a = 0x67452301;
  var b = 0xefcdab89;
  var c = 0x98badcfe;
  var d = 0x10325476;

  for (var off = 0; off < withPad.length; off += 64) {
    var x = new Array(16);
    for (var j = 0; j < 16; j++) {
      var k = off + j * 4;
      x[j] =
        withPad[k] |
        (withPad[k + 1] << 8) |
        (withPad[k + 2] << 16) |
        (withPad[k + 3] << 24);
    }
    var aa = a,
      bb = b,
      cc = c,
      dd = d;

    a = FF(a, b, c, d, x[0], 7, 0xd76aa478);
    d = FF(d, a, b, c, x[1], 12, 0xe8c7b756);
    c = FF(c, d, a, b, x[2], 17, 0x242070db);
    b = FF(b, c, d, a, x[3], 22, 0xc1bdceee);
    a = FF(a, b, c, d, x[4], 7, 0xf57c0faf);
    d = FF(d, a, b, c, x[5], 12, 0x4787c62a);
    c = FF(c, d, a, b, x[6], 17, 0xa8304613);
    b = FF(b, c, d, a, x[7], 22, 0xfd469501);
    a = FF(a, b, c, d, x[8], 7, 0x698098d8);
    d = FF(d, a, b, c, x[9], 12, 0x8b44f7af);
    c = FF(c, d, a, b, x[10], 17, 0xffff5bb1);
    b = FF(b, c, d, a, x[11], 22, 0x895cd7be);
    a = FF(a, b, c, d, x[12], 7, 0x6b901122);
    d = FF(d, a, b, c, x[13], 12, 0xfd987193);
    c = FF(c, d, a, b, x[14], 17, 0xa679438e);
    b = FF(b, c, d, a, x[15], 22, 0x49b40821);

    a = GG(a, b, c, d, x[1], 5, 0xf61e2562);
    d = GG(d, a, b, c, x[6], 9, 0xc040b340);
    c = GG(c, d, a, b, x[11], 14, 0x265e5a51);
    b = GG(b, c, d, a, x[0], 20, 0xe9b6c7aa);
    a = GG(a, b, c, d, x[5], 5, 0xd62f105d);
    d = GG(d, a, b, c, x[10], 9, 0x02441453);
    c = GG(c, d, a, b, x[15], 14, 0xd8a1e681);
    b = GG(b, c, d, a, x[4], 20, 0xe7d3fbc8);
    a = GG(a, b, c, d, x[9], 5, 0x21e1cde6);
    d = GG(d, a, b, c, x[14], 9, 0xc33707d6);
    c = GG(c, d, a, b, x[3], 14, 0xf4d50d87);
    b = GG(b, c, d, a, x[8], 20, 0x455a14ed);
    a = GG(a, b, c, d, x[13], 5, 0xa9e3e905);
    d = GG(d, a, b, c, x[2], 9, 0xfcefa3f8);
    c = GG(c, d, a, b, x[7], 14, 0x676f02d9);
    b = GG(b, c, d, a, x[12], 20, 0x8d2a4c8a);

    a = HH(a, b, c, d, x[5], 4, 0xfffa3942);
    d = HH(d, a, b, c, x[8], 11, 0x8771f681);
    c = HH(c, d, a, b, x[11], 16, 0x6d9d6122);
    b = HH(b, c, d, a, x[14], 23, 0xfde5380c);
    a = HH(a, b, c, d, x[1], 4, 0xa4beea44);
    d = HH(d, a, b, c, x[4], 11, 0x4bdecfa9);
    c = HH(c, d, a, b, x[7], 16, 0xf6bb4b60);
    b = HH(b, c, d, a, x[10], 23, 0xbebfbc70);
    a = HH(a, b, c, d, x[13], 4, 0x289b7ec6);
    d = HH(d, a, b, c, x[0], 11, 0xeaa127fa);
    c = HH(c, d, a, b, x[3], 16, 0xd4ef3085);
    b = HH(b, c, d, a, x[6], 23, 0x04881d05);
    a = HH(a, b, c, d, x[9], 4, 0xd9d4d039);
    d = HH(d, a, b, c, x[12], 11, 0xe6db99e5);
    c = HH(c, d, a, b, x[15], 16, 0x1fa27cf8);
    b = HH(b, c, d, a, x[2], 23, 0xc4ac5665);

    a = II(a, b, c, d, x[0], 6, 0xf4292244);
    d = II(d, a, b, c, x[7], 10, 0x432aff97);
    c = II(c, d, a, b, x[14], 15, 0xab9423a7);
    b = II(b, c, d, a, x[5], 21, 0xfc93a039);
    a = II(a, b, c, d, x[12], 6, 0x655b59c3);
    d = II(d, a, b, c, x[3], 10, 0x8f0ccc92);
    c = II(c, d, a, b, x[10], 15, 0xffeff47d);
    b = II(b, c, d, a, x[1], 21, 0x85845dd1);
    a = II(a, b, c, d, x[8], 6, 0x6fa87e4f);
    d = II(d, a, b, c, x[15], 10, 0xfe2ce6e0);
    c = II(c, d, a, b, x[6], 15, 0xa3014314);
    b = II(b, c, d, a, x[13], 21, 0x4e0811a1);
    a = II(a, b, c, d, x[4], 6, 0xf7537e82);
    d = II(d, a, b, c, x[11], 10, 0xbd3af235);
    c = II(c, d, a, b, x[2], 15, 0x2ad7d2bb);
    b = II(b, c, d, a, x[9], 21, 0xeb86d391);

    a = add(a, aa);
    b = add(b, bb);
    c = add(c, cc);
    d = add(d, dd);
  }

  return hex32(a) + hex32(b) + hex32(c) + hex32(d);
}

function hex32(n) {
  var s = "";
  for (var i = 0; i < 4; i++) {
    var h = ((n >>> (i * 8)) & 0xff).toString(16);
    s += h.length === 1 ? "0" + h : h;
  }
  return s;
}

function canonicalQuery(qs) {
  return qs
    .split("&")
    .filter(Boolean)
    .map(function (kv) {
      var i = kv.indexOf("=");
      if (i < 0) return kv;
      return (
        kv.slice(0, i) +
        "=" +
        decodeURIComponent(kv.slice(i + 1)).split("+").join(" ")
      );
    })
    .join("&");
}

function signParams(qs) {
  var now = Date.now();
  var pub = String(now);
  var key = FALLBACK_KEYS[now % 8];
  var vv = md5(pub + "&" + canonicalQuery(qs).toLowerCase() + "&" + key);
  return "vv=" + vv + "&pub=" + pub;
}

function buildQuery(params) {
  var parts = [];
  var keys = Object.keys(params || {});
  for (var i = 0; i < keys.length; i++) {
    var k = keys[i];
    var v = params[k];
    if (v === undefined || v === null) continue;
    parts.push(k + "=" + encodeURIComponent(String(v)).replace(/%2C/g, ","));
  }
  return parts.join("&");
}

function unwrapResponse(raw) {
  var parsed = typeof raw === "string" ? JSON.parse(raw) : raw;
  var data = parsed && parsed.data;
  if (!data || typeof data.code !== "number") {
    throw new Error("接口返回格式异常");
  }
  if (data.code === 0) return data.info;
  if (data.code === 5) throw new Error("触发人机验证，请稍后再试");
  throw new Error(data.msg || "接口错误: " + data.code);
}

async function apiGet(host, path, params) {
  var merged = Object.assign({}, params || {}, { v: 1 });
  var qs = buildQuery(merged);
  var url = host + path + "?" + qs + "&" + signParams(qs);
  var res = await Widget.http.get(url, {
    headers: { "User-Agent": BROWSER_UA },
  });
  return unwrapResponse(res.data);
}

async function apiPost(host, path, query, form) {
  var q = Object.assign({}, query || {}, { v: 1 });
  var url = host + path + "?" + buildQuery(q);
  var body = buildQuery(form || {});
  var signed = body + "&" + signParams(body);
  var res = await Widget.http.post(url, signed, {
    headers: {
      "User-Agent": BROWSER_UA,
      "Content-Type": "application/x-www-form-urlencoded",
    },
  });
  return unwrapResponse(res.data);
}

function imageUrl(pic) {
  if (!pic) return "";
  if (/^https?:\/\//.test(pic)) return pic;
  return IMG_BASE + (pic.charAt(0) === "/" ? "" : "/") + pic;
}

function toVideoItem(v, mediaType) {
  var id = v.key || v.contxt || "";
  var rawPic = v.image || (v.imgPath ? v.imgPath.replace("s.", ".") : "");
  var pic = imageUrl(rawPic);
  var yearMatch = /^\d{4}/.exec(v.postTime || "");
  var year = v.year || v.post_Year || (yearMatch ? yearMatch[0] : "");
  var score = Number(v.score) || Number(v.rating) || 0;
  var descParts = [];
  if (v.lastName) descParts.push(v.lastName);
  if (v.regional) descParts.push(v.regional);
  if (year) descParts.push(String(year));

  return {
    id: id,
    type: "url",
    title: v.title || "",
    posterPath: pic,
    coverUrl: pic,
    releaseDate: year ? String(year) : "",
    mediaType: mediaType || "tv",
    rating: score ? String(score) : "",
    description: descParts.join(" · "),
    link: "kubb://video/" + id,
  };
}

async function resolveStream(id, isEpisodeKey) {
  var info = await apiGet(HOST_M10, "/v3/video/play", {
    cinema: 1,
    id: id,
    a: isEpisodeKey ? 0 : 1,
    lang: "none",
    usersign: 1,
    region: "US",
    device: 1,
    isMasterSupport: 1,
  });
  var p = info && info[0];
  var clarity = (p && p.clarity) || [];
  var tier = null;
  for (var i = 0; i < clarity.length; i++) {
    if (clarity[i].isEnabled && clarity[i].path && clarity[i].path.result) {
      tier = clarity[i];
      break;
    }
  }
  var url = tier && tier.path ? tier.path.result : "";
  if (!url && p && Array.isArray(p.flvPathList)) {
    for (var j = 0; j < p.flvPathList.length; j++) {
      var f = p.flvPathList[j];
      if (f.isHls && !f.link && f.result) {
        url = f.result;
        break;
      }
    }
  }
  if (!url) {
    throw new Error("该集暂无法播放（可能需要 VIP）");
  }
  return {
    url: url,
    label: tier ? tier.description + " " + tier.title + "P" : "HLS",
  };
}

// ---------------------------------------------------------------------------
// Module handlers
// ---------------------------------------------------------------------------

async function loadCategory(params) {
  var p = params || {};
  var cid = p.cid || "0,1,4";
  var orderby = p.orderby || "1";
  var page = Number(p.page || 1);
  var info = await apiGet(HOST_M10, "/api/list/Search", {
    cinema: 1,
    page: page,
    size: 24,
    orderby: orderby,
    desc: 1,
    cid: cid,
    isserial: -1,
    isIndex: -1,
    isfree: -1,
    isVertical: -1,
  });
  var list = (info && info[0] && info[0].result) || [];
  var mediaType = cid === "0,1,3" ? "movie" : "tv";
  return list.map(function (v) {
    return toVideoItem(v, mediaType);
  });
}

async function loadRank(params) {
  var p = params || {};
  var cid = p.cid || "0,1,4";
  var period = p.period || "week";
  var info = await apiGet(HOST_RANK, "/api/list/GetVideoRank", {
    key: "All",
    cinema: 1,
  });
  var group = info && info["false_" + cid];
  var list = (group && group[period]) || [];
  var mediaType = cid === "0,1,3" ? "movie" : "tv";
  return list.map(function (v) {
    return toVideoItem(v, mediaType);
  });
}

async function search(params) {
  var p = params || {};
  var keyword = String(p.keyword || "").trim();
  if (!keyword) return [];
  var page = Number(p.page || 1);
  var info = await apiPost(
    HOST_RANK,
    "/v3/list/briefsearch",
    {
      tags: keyword,
      orderby: 4,
      page: page,
      size: 24,
      desc: 1,
      isserial: -1,
    },
    { tags: keyword }
  );
  var list = (info && info[0] && info[0].result) || [];
  return list.map(function (v) {
    return toVideoItem(v, "tv");
  });
}

// ---------------------------------------------------------------------------
// Detail & On-Demand Stream Resolution
// ---------------------------------------------------------------------------

async function loadDetail(link) {
  var raw = String(link || "");

  // Case 1: Clicked an individual episode -> resolve stream on-demand
  if (raw.indexOf("kubb://ep/") === 0) {
    var epKey = raw.slice("kubb://ep/".length);
    var stream = await resolveStream(epKey, true);
    return {
      id: epKey,
      type: "url",
      link: raw,
      videoUrl: stream.url,
      customHeaders: PLAY_HEADERS,
      playerType: "app",
    };
  }

  // Case 2: Opened a movie/series detail page
  var videoId = raw.indexOf("kubb://video/") === 0
    ? raw.slice("kubb://video/".length)
    : raw;

  var detailInfo = await apiGet(HOST_M10, "/v3/video/detail", {
    cinema: 1,
    device: 1,
    player: "CkPlayer",
    tech: "HLS",
    country: "HU",
    lang: "cns",
    id: videoId,
    region: "US",
  });
  var d = detailInfo && detailInfo[0];
  if (!d) throw new Error("视频不存在");

  var playlistInfo = await apiGet(HOST_M10, "/v3/video/languagesplaylist", {
    cinema: 1,
    vid: videoId,
    lsk: 1,
    taxis: 1,
    cid: d.cid,
  });
  var playList = (playlistInfo && playlistInfo[0] && playlistInfo[0].playList) || [];

  var pic = imageUrl(d.image);
  var mediaType = playList.length <= 1 ? "movie" : "tv";
  var episodeItems = playList.map(function (e, idx) {
    return {
      id: e.key,
      type: "url",
      title: e.name || "第 " + (idx + 1) + " 集",
      episode: idx + 1,
      posterPath: pic,
      coverUrl: pic,
      link: "kubb://ep/" + e.key,
      playerType: "app",
    };
  });

  var item = {
    id: d.key || videoId,
    type: "url",
    title: d.title || "",
    posterPath: pic,
    coverUrl: pic,
    backdropPath: pic,
    releaseDate: d.year ? String(d.year) : "",
    mediaType: mediaType,
    rating: d.score ? String(d.score) : "",
    genreTitle: d.cidMapper || "",
    description: d.contxt || "",
    link: "kubb://video/" + (d.key || videoId),
    episodeItems: episodeItems,
    playerType: "app",
  };

  // For single-episode movies, resolve stream immediately so Play works in one click
  if (playList.length === 1) {
    try {
      var movieStream = await resolveStream(playList[0].key, true);
      item.videoUrl = movieStream.url;
      item.customHeaders = PLAY_HEADERS;
    } catch (e) {
      console.error("电影解析失败:", e);
    }
  }

  return item;
}

async function loadResource(params) {
  var p = params || {};
  var raw = String(p.link || p.id || "");
  if (!raw) return [];

  var isEp = raw.indexOf("kubb://ep/") === 0;
  var targetId = isEp
    ? raw.slice("kubb://ep/".length)
    : raw.indexOf("kubb://video/") === 0
      ? raw.slice("kubb://video/".length)
      : raw;

  var stream = await resolveStream(targetId, isEp);
  return [
    {
      name: "酷播 " + stream.label,
      description: "HLS 免费线路（按需直连）",
      url: stream.url,
      customHeaders: PLAY_HEADERS,
      playerType: "app",
    },
  ];
}
