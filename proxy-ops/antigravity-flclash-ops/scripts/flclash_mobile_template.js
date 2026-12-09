// FlClash Mobile (Android) Override Script Template
// - Standard single-argument entry: function main(config)
// - Enforced encrypted DoH (doh.pub + geosite:cn + Google/Cloudflare DoH)
// - Battery-friendly sticky selection (url-test, tolerance: 5000, interval: 300, max-failed-times: 2, lazy: true)
//   Worst-case failover = interval x max-failed-times (300 x 2 = 10 min). On desktop lower interval to 60 (~2 min).
//   `fallback` is deliberately never used: it is NOT sticky and switches back as soon as node #1 recovers.
// - Per-country and per-city Gemini-verified url-test groups + safe CUSTOM_NOTES annotation
//   Group names say "自动选择" because that is what Clash Verge calls `url-test`; "故障转移" means `fallback`.
//
// Usage:
//   1. Replace placeholder provider/node names in AUDIT_DATA and CUSTOM_NOTES with your own probed results.
//   2. Import into Android FlClash -> Profiles -> Scripts and enable it.
//   3. Disable FlClash's built-in "Override DNS" toggle if you want ENFORCED_DNS below to take effect.

const CUSTOM_NOTES = {
  // Example: "<original-node-name>": "Gemini真通·国家-城市"
  "US-Unlock-01": "Gemini真通·美-洛杉矶",
  "US-Unlock-02": "Gemini真通·美-洛杉矶",
  "JP-Unlock-01": "Gemini真通·日-东京",
};

const DIRECT_RULES = [
  "DOMAIN,account.live.com,DIRECT",
  "DOMAIN,login.live.com,DIRECT",
  "DOMAIN-SUFFIX,msftconnecttest.com,DIRECT",
  "DOMAIN-SUFFIX,microsoft.com,DIRECT",
  "DOMAIN-SUFFIX,doubao.com,DIRECT",
  "DOMAIN-SUFFIX,volces.com,DIRECT",
  "DOMAIN-SUFFIX,volccdn.com,DIRECT",
  "DOMAIN-SUFFIX,volcgslb.com,DIRECT",
  "DOMAIN-SUFFIX,bytegoofy.com,DIRECT",
  "DOMAIN-SUFFIX,snssdk.com,DIRECT",
  "DOMAIN-SUFFIX,bytedns1.com,DIRECT",
  "DOMAIN-SUFFIX,bytedns3.com,DIRECT",
];

const AI_PROXY_DOMAINS = [
  "antigravity.google",
  "daily-cloudcode-pa.googleapis.com",
  "aicode.googleapis.com",
  "generativelanguage.googleapis.com",
  "gemini.google.com",
  "googleapis.com",
  "google.com",
  "gstatic.com",
  "googleusercontent.com",
  "googlevideo.com",
  "youtube.com",
  "youtu.be",
  "ytimg.com",
  "openai.com",
  "chatgpt.com",
  "oaistatic.com",
  "oaiusercontent.com",
  "auth0.com",
  "openaiapi-site.azureedge.net",
  "challenges.cloudflare.com",
  "turnstile.com",
  "anthropic.com",
  "claude.ai",
  "claudeusercontent.com",
];

const ENFORCED_DNS = {
  enable: true,
  "prefer-h3": false,
  ipv6: false,
  "use-hosts": false,
  "use-system-hosts": false,
  "respect-rules": true,
  "enhanced-mode": "fake-ip",
  "fake-ip-range": "198.18.0.1/16",
  "fake-ip-filter-mode": "blacklist",
  "fake-ip-filter": [
    "*.lan",
    "*.local",
    "localhost.ptlogin2.qq.com",
    "+.msftconnecttest.com",
    "+.msftncsi.com",
    "time.*.com",
    "time.*.gov",
    "time.*.edu.cn",
    "time.*.apple.com",
    "ntp.*.com",
    "+.ntp.org.cn",
    "stun.*.*",
    "stun.*.*.*",
  ],
  "default-nameserver": ["119.29.29.29", "223.5.5.5"],
  "proxy-server-nameserver": ["https://doh.pub/dns-query"],
  "direct-nameserver": ["https://doh.pub/dns-query"],
  nameserver: [
    "https://dns.google/dns-query",
    "https://cloudflare-dns.com/dns-query",
  ],
  "nameserver-policy": {
    "geosite:cn": ["https://doh.pub/dns-query"],
    "+.cn": ["https://doh.pub/dns-query"],
    "+.microsoft.com": ["https://doh.pub/dns-query"],
    "+.msftconnecttest.com": ["https://doh.pub/dns-query"],
    "+.msftncsi.com": ["https://doh.pub/dns-query"],
    "+.doubao.com": ["https://doh.pub/dns-query"],
    "+.volces.com": ["https://doh.pub/dns-query"],
    "+.volccdn.com": ["https://doh.pub/dns-query"],
    "+.volcgslb.com": ["https://doh.pub/dns-query"],
    "+.bytedance.com": ["https://doh.pub/dns-query"],
    "+.byteimg.com": ["https://doh.pub/dns-query"],
    "+.bytegoofy.com": ["https://doh.pub/dns-query"],
    "+.snssdk.com": ["https://doh.pub/dns-query"],
    "+.bytedns1.com": ["https://doh.pub/dns-query"],
    "+.bytedns3.com": ["https://doh.pub/dns-query"],
    "+.local": "system",
    "+.lan": "system",
  },
};

const COUNTRY_META = {
  US: "🇺🇸 美国",
  JP: "🇯🇵 日本",
  SG: "🇸🇬 新加坡",
  TW: "🇹🇼 台湾",
  CA: "🇨🇦 加拿大",
};

const AUDIT_DATA = {
  ProviderA: {
    selector: "PROXY",
    ai_all: ["US-Unlock-01", "US-Unlock-02", "JP-Unlock-01"],
    ai_by_country: {
      US: ["US-Unlock-01", "US-Unlock-02"],
      JP: ["JP-Unlock-01"],
    },
    ai_by_city: {
      "🇺🇸 美国-洛杉矶": ["US-Unlock-01", "US-Unlock-02"],
      "🇯🇵 日本-东京": ["JP-Unlock-01"],
    },
  },
};

function makeStickyGroup(name, proxies) {
  return {
    name,
    type: "url-test",
    proxies,
    url: "https://www.gstatic.com/generate_204",
    interval: 300,
    tolerance: 5000,
    timeout: 3000,
    "max-failed-times": 2,
    lazy: true,
    "expected-status": "204",
  };
}

function main(config) {
  config.ipv6 = false;
  config["keep-alive-idle"] = 30;
  config["keep-alive-interval"] = 30;
  config["disable-keep-alive"] = false;
  config["tcp-concurrent"] = true;
  config["unified-delay"] = true;
  config.dns = ENFORCED_DNS;

  const groups = config["proxy-groups"] || [];
  const nodeNames = new Set((config.proxies || []).map(node => node.name));

  // Convert all native fallback groups to sticky url-test (switch only on failures, never failback)
  for (const g of groups) {
    if (g.type === "fallback") {
      g.type = "url-test";
      g.tolerance = 5000;
      g.interval = Math.min(Number(g.interval) || 300, 300);
      g.timeout = 3000;
      g["max-failed-times"] = 2;
      g.lazy = true;
    }
  }

  const matchedEntry = Object.entries(AUDIT_DATA).find(([, spec]) =>
    groups.some(g => g.type === "select" && g.name === spec.selector)
  );
  let proxyTarget = "PROXY";
  if (matchedEntry) {
    const [subName, spec] = matchedEntry;
    proxyTarget = spec.selector;
    const mainGroup = groups.find(g => g.type === "select" && g.name === spec.selector);
    const addedGroups = [];
    const pushUniqueGroup = (grp) => {
      if (!groups.some(g => g.name === grp.name) && !addedGroups.some(g => g.name === grp.name)) {
        addedGroups.push(grp);
      }
    };

    const aiAllMembers = (spec.ai_all || []).filter(n => nodeNames.has(n));
    const aiCountryGroupNames = [];
    for (const [cc, membersRaw] of Object.entries(spec.ai_by_country || {})) {
      const members = membersRaw.filter(n => nodeNames.has(n));
      if (!members.length) continue;
      const gname = `${subName} · Gemini真通 · ${COUNTRY_META[cc] || cc}自动选择`;
      pushUniqueGroup(makeStickyGroup(gname, members));
      aiCountryGroupNames.push(gname);
    }

    const aiCityGroupNames = [];
    for (const [cityLabel, membersRaw] of Object.entries(spec.ai_by_city || {})) {
      const members = membersRaw.filter(n => nodeNames.has(n));
      if (!members.length) continue;
      const gname = `${subName} · Gemini真通 · ${cityLabel}自动选择`;
      pushUniqueGroup(makeStickyGroup(gname, members));
      aiCityGroupNames.push(gname);
    }

    const aiTopGroups = [];
    if (aiAllMembers.length) {
      const aiAllName = `${subName} · Gemini实测真通（自动选择）`;
      pushUniqueGroup(makeStickyGroup(aiAllName, aiAllMembers));
      aiTopGroups.push(aiAllName);

      const aiManualName = `${subName} · Gemini实测真通（按国家/城市选择）`;
      pushUniqueGroup({
        name: aiManualName,
        type: "select",
        proxies: [...aiCountryGroupNames, ...aiCityGroupNames, ...aiAllMembers],
      });
      aiTopGroups.push(aiManualName);
    }

    const orderedNew = [
      ...aiTopGroups.map(n => addedGroups.find(g => g.name === n)).filter(Boolean),
      ...aiCountryGroupNames.map(n => addedGroups.find(g => g.name === n)).filter(Boolean),
      ...aiCityGroupNames.map(n => addedGroups.find(g => g.name === n)).filter(Boolean),
    ];
    const mainIdx = groups.indexOf(mainGroup);
    groups.splice(mainIdx + 1, 0, ...orderedNew);
    const orderedNames = orderedNew.map(g => g.name);
    const existingChoices = (mainGroup.proxies || []).filter(n => !orderedNames.includes(n));
    mainGroup.proxies = [...orderedNames, ...existingChoices];
  } else {
    const firstSel = groups.find(g => g.type === "select" && g.name !== "GLOBAL");
    if (firstSel) proxyTarget = firstSel.name;
  }

  // Rules: DIRECT_RULES + explicit AI_PROXY_DOMAINS + cleaned native rules + GEOSITE,cn,DIRECT
  const aiProxyRules = AI_PROXY_DOMAINS.map(d => `DOMAIN-SUFFIX,${d},${proxyTarget}`);
  const topRules = [...DIRECT_RULES, ...aiProxyRules];
  const topSet = new Set(topRules);
  const nativeRules = (config.rules || []).filter(rule => {
    const s = String(rule).trim();
    if (topSet.has(s) || s === "GEOSITE,cn,DIRECT") return false;
    if (/safebrowsing\.googleapis\.com\s*,\s*DIRECT/i.test(s)) return false;
    return true;
  });
  const insertAt = nativeRules.findIndex(
    rule => /^GEOIP,CN,DIRECT\b/i.test(rule) || /^MATCH,/i.test(rule)
  );
  const mergedRules = [...nativeRules];
  if (insertAt >= 0) {
    mergedRules.splice(insertAt, 0, "GEOSITE,cn,DIRECT");
  } else {
    mergedRules.push("GEOSITE,cn,DIRECT");
  }
  config.rules = [...topRules, ...mergedRules];

  // Safe CUSTOM_NOTES rename across proxies, proxy-groups, and rules
  const renameMap = new Map();
  for (const [origName, note] of Object.entries(CUSTOM_NOTES)) {
    const cleanNote = String(note || "").trim();
    if (!cleanNote || !nodeNames.has(origName)) continue;
    const targetName = `${origName} [${cleanNote}]`;
    if (!nodeNames.has(targetName) && !groups.some(g => g.name === targetName)) {
      renameMap.set(origName, targetName);
    }
  }
  if (renameMap.size > 0) {
    for (const node of config.proxies || []) {
      if (renameMap.has(node.name)) node.name = renameMap.get(node.name);
      if (renameMap.has(node["dialer-proxy"])) node["dialer-proxy"] = renameMap.get(node["dialer-proxy"]);
    }
    for (const g of groups) {
      if (Array.isArray(g.proxies)) {
        g.proxies = g.proxies.map(n => renameMap.get(n) || n);
      }
    }
    config.rules = (config.rules || []).map(rule => {
      const parts = String(rule).split(",");
      let tip = parts.length - 1;
      while (tip > 0 && /^(?:no-resolve|src|dst)$/i.test(parts[tip].trim())) tip--;
      const t = parts[tip].trim();
      if (renameMap.has(t)) {
        parts[tip] = renameMap.get(t);
        return parts.join(",");
      }
      return rule;
    });
  }

  return config;
}
