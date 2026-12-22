// 由 input/generate.py 生成；请勿手改。
// 原始字段：film_id / day / gross_wan（万元）/ screenings / audience；
// 平均票价、上座率、当日份额、名次、累计票房由 reference/engine.js 按 brief.md §4 推导。
window.STORY_DATA = {
  "meta": {
    "story": "七日银幕 · 2026 春节档票房解剖",
    "publisher": "银幕观察 SCREEN OBSERVER（虚构）",
    "festival": "2026 春节档",
    "range": "2026-02-17（初一）至 2026-02-23（初七）",
    "unit": "万元",
    "seats_per_screen": 100,
    "days": [
      {
        "day": 1,
        "label": "初一",
        "date": "2026-02-17",
        "weekday": "周二",
        "short": "2/17"
      },
      {
        "day": 2,
        "label": "初二",
        "date": "2026-02-18",
        "weekday": "周三",
        "short": "2/18"
      },
      {
        "day": 3,
        "label": "初三",
        "date": "2026-02-19",
        "weekday": "周四",
        "short": "2/19"
      },
      {
        "day": 4,
        "label": "初四",
        "date": "2026-02-20",
        "weekday": "周五",
        "short": "2/20"
      },
      {
        "day": 5,
        "label": "初五",
        "date": "2026-02-21",
        "weekday": "周六",
        "short": "2/21"
      },
      {
        "day": 6,
        "label": "初六",
        "date": "2026-02-22",
        "weekday": "周日",
        "short": "2/22"
      },
      {
        "day": 7,
        "label": "初七",
        "date": "2026-02-23",
        "weekday": "周一",
        "short": "2/23"
      }
    ],
    "note": "全部影片、主创、票房与场次均为虚构合成，仅用于出题与评测；不含任何真实票房或个人信息。",
    "seed_note": "固定常量表（非随机）；本文件即唯一数据源"
  },
  "films": [
    {
      "id": "f1",
      "title": "长夜将明",
      "genre": "剧情",
      "rating": 8.9,
      "director": "沈知远",
      "tagline": "一桩旧案，在除夕夜重新开口。",
      "note": ""
    },
    {
      "id": "f2",
      "title": "山海之间",
      "genre": "动画",
      "rating": 8.6,
      "director": "陆青禾",
      "tagline": "少年与神兽，翻过九座山。",
      "note": ""
    },
    {
      "id": "f3",
      "title": "第七封信",
      "genre": "爱情",
      "rating": 7.8,
      "director": "顾南舟",
      "tagline": "寄不出的七封信，写给同一个人。",
      "note": ""
    },
    {
      "id": "f4",
      "title": "铁轨上的风",
      "genre": "动作",
      "rating": 7.5,
      "director": "白砚",
      "tagline": "一列失控的货运列车，和一群追风的人。",
      "note": ""
    },
    {
      "id": "f5",
      "title": "雾港",
      "genre": "悬疑",
      "rating": 7.2,
      "director": "江渡",
      "tagline": "雾散之前，没有人知道港口藏着什么。",
      "note": "初三后撤档"
    },
    {
      "id": "f6",
      "title": "小满的春天",
      "genre": "家庭",
      "rating": 8.1,
      "director": "苏禾",
      "tagline": "小满和一只会说话的蜗牛，等一场春雨。",
      "note": ""
    },
    {
      "id": "f7",
      "title": "霓虹之下",
      "genre": "喜剧",
      "rating": 7.9,
      "director": "罗一鸣",
      "tagline": "加班到凌晨三点，生活突然开始讲笑话。",
      "note": ""
    },
    {
      "id": "f8",
      "title": "雪落无声",
      "genre": "文艺",
      "rating": 8.4,
      "director": "叶秋白",
      "tagline": "一场雪，覆盖了小镇所有的秘密。",
      "note": ""
    }
  ],
  "rows": [
    {
      "film_id": "f1",
      "day": 1,
      "gross_wan": 8420.0,
      "screenings": 39717,
      "audience": 1588679
    },
    {
      "film_id": "f2",
      "day": 1,
      "gross_wan": 6880.0,
      "screenings": 35703,
      "audience": 1463830
    },
    {
      "film_id": "f3",
      "day": 1,
      "gross_wan": 4260.0,
      "screenings": 31556,
      "audience": 946667
    },
    {
      "film_id": "f4",
      "day": 1,
      "gross_wan": 5120.0,
      "screenings": 31664,
      "audience": 1044898
    },
    {
      "film_id": "f5",
      "day": 1,
      "gross_wan": 2860.0,
      "screenings": 30233,
      "audience": 665116
    },
    {
      "film_id": "f6",
      "day": 1,
      "gross_wan": 5640.0,
      "screenings": 39303,
      "audience": 1375610
    },
    {
      "film_id": "f7",
      "day": 1,
      "gross_wan": 3480.0,
      "screenings": 29097,
      "audience": 756522
    },
    {
      "film_id": "f8",
      "day": 1,
      "gross_wan": 1840.0,
      "screenings": 24831,
      "audience": 471795
    },
    {
      "film_id": "f1",
      "day": 2,
      "gross_wan": 7650.0,
      "screenings": 37722,
      "audience": 1471154
    },
    {
      "film_id": "f2",
      "day": 2,
      "gross_wan": 6420.0,
      "screenings": 34891,
      "audience": 1395652
    },
    {
      "film_id": "f3",
      "day": 2,
      "gross_wan": 3980.0,
      "screenings": 31191,
      "audience": 904545
    },
    {
      "film_id": "f4",
      "day": 2,
      "gross_wan": 4680.0,
      "screenings": 30469,
      "audience": 975000
    },
    {
      "film_id": "f5",
      "day": 2,
      "gross_wan": 2140.0,
      "screenings": 25476,
      "audience": 509524
    },
    {
      "film_id": "f6",
      "day": 2,
      "gross_wan": 5280.0,
      "screenings": 38824,
      "audience": 1320000
    },
    {
      "film_id": "f7",
      "day": 2,
      "gross_wan": 3220.0,
      "screenings": 28622,
      "audience": 715556
    },
    {
      "film_id": "f8",
      "day": 2,
      "gross_wan": 1720.0,
      "screenings": 25146,
      "audience": 452632
    },
    {
      "film_id": "f1",
      "day": 3,
      "gross_wan": 6980.0,
      "screenings": 35324,
      "audience": 1342308
    },
    {
      "film_id": "f2",
      "day": 3,
      "gross_wan": 5960.0,
      "screenings": 33222,
      "audience": 1295652
    },
    {
      "film_id": "f3",
      "day": 3,
      "gross_wan": 3560.0,
      "screenings": 28896,
      "audience": 809091
    },
    {
      "film_id": "f4",
      "day": 3,
      "gross_wan": 4210.0,
      "screenings": 28293,
      "audience": 877083
    },
    {
      "film_id": "f5",
      "day": 3,
      "gross_wan": 1280.0,
      "screenings": 16931,
      "audience": 304762
    },
    {
      "film_id": "f6",
      "day": 3,
      "gross_wan": 4820.0,
      "screenings": 36515,
      "audience": 1205000
    },
    {
      "film_id": "f7",
      "day": 3,
      "gross_wan": 2860.0,
      "screenings": 26482,
      "audience": 635556
    },
    {
      "film_id": "f8",
      "day": 3,
      "gross_wan": 1560.0,
      "screenings": 24149,
      "audience": 410526
    },
    {
      "film_id": "f1",
      "day": 4,
      "gross_wan": 5860.0,
      "screenings": 31917,
      "audience": 1149020
    },
    {
      "film_id": "f2",
      "day": 4,
      "gross_wan": 5240.0,
      "screenings": 31471,
      "audience": 1164444
    },
    {
      "film_id": "f3",
      "day": 4,
      "gross_wan": 3020.0,
      "screenings": 27013,
      "audience": 702326
    },
    {
      "film_id": "f4",
      "day": 4,
      "gross_wan": 3480.0,
      "screenings": 25532,
      "audience": 740426
    },
    {
      "film_id": "f5",
      "day": 4,
      "gross_wan": 0.0,
      "screenings": 0,
      "audience": 0
    },
    {
      "film_id": "f6",
      "day": 4,
      "gross_wan": 4260.0,
      "screenings": 35236,
      "audience": 1092308
    },
    {
      "film_id": "f7",
      "day": 4,
      "gross_wan": 2480.0,
      "screenings": 25620,
      "audience": 563636
    },
    {
      "film_id": "f8",
      "day": 4,
      "gross_wan": 1360.0,
      "screenings": 24505,
      "audience": 367568
    },
    {
      "film_id": "f1",
      "day": 5,
      "gross_wan": 6480.0,
      "screenings": 31350,
      "audience": 1222642
    },
    {
      "film_id": "f2",
      "day": 5,
      "gross_wan": 5760.0,
      "screenings": 30638,
      "audience": 1225532
    },
    {
      "film_id": "f3",
      "day": 5,
      "gross_wan": 3240.0,
      "screenings": 24828,
      "audience": 720000
    },
    {
      "film_id": "f4",
      "day": 5,
      "gross_wan": 3760.0,
      "screenings": 23980,
      "audience": 767347
    },
    {
      "film_id": "f5",
      "day": 5,
      "gross_wan": 0.0,
      "screenings": 0,
      "audience": 0
    },
    {
      "film_id": "f6",
      "day": 5,
      "gross_wan": 4680.0,
      "screenings": 33572,
      "audience": 1141463
    },
    {
      "film_id": "f7",
      "day": 5,
      "gross_wan": 3240.0,
      "screenings": 22011,
      "audience": 704348
    },
    {
      "film_id": "f8",
      "day": 5,
      "gross_wan": 1480.0,
      "screenings": 21083,
      "audience": 379487
    },
    {
      "film_id": "f1",
      "day": 6,
      "gross_wan": 5920.0,
      "screenings": 29960,
      "audience": 1138462
    },
    {
      "film_id": "f2",
      "day": 6,
      "gross_wan": 5380.0,
      "screenings": 29989,
      "audience": 1169565
    },
    {
      "film_id": "f3",
      "day": 6,
      "gross_wan": 3080.0,
      "screenings": 25000,
      "audience": 700000
    },
    {
      "film_id": "f4",
      "day": 6,
      "gross_wan": 3540.0,
      "screenings": 23790,
      "audience": 737500
    },
    {
      "film_id": "f5",
      "day": 6,
      "gross_wan": 0.0,
      "screenings": 0,
      "audience": 0
    },
    {
      "film_id": "f6",
      "day": 6,
      "gross_wan": 4420.0,
      "screenings": 33485,
      "audience": 1105000
    },
    {
      "film_id": "f7",
      "day": 6,
      "gross_wan": 2540.0,
      "screenings": 20905,
      "audience": 564444
    },
    {
      "film_id": "f8",
      "day": 6,
      "gross_wan": 1400.0,
      "screenings": 21672,
      "audience": 368421
    },
    {
      "film_id": "f1",
      "day": 7,
      "gross_wan": 4780.0,
      "screenings": 26779,
      "audience": 937255
    },
    {
      "film_id": "f2",
      "day": 7,
      "gross_wan": 4360.0,
      "screenings": 26914,
      "audience": 968889
    },
    {
      "film_id": "f3",
      "day": 7,
      "gross_wan": 2540.0,
      "screenings": 23628,
      "audience": 590698
    },
    {
      "film_id": "f4",
      "day": 7,
      "gross_wan": 2960.0,
      "screenings": 22492,
      "audience": 629787
    },
    {
      "film_id": "f5",
      "day": 7,
      "gross_wan": 0.0,
      "screenings": 0,
      "audience": 0
    },
    {
      "film_id": "f6",
      "day": 7,
      "gross_wan": 3680.0,
      "screenings": 31453,
      "audience": 943590
    },
    {
      "film_id": "f7",
      "day": 7,
      "gross_wan": 2540.0,
      "screenings": 27489,
      "audience": 577273
    },
    {
      "film_id": "f8",
      "day": 7,
      "gross_wan": 1240.0,
      "screenings": 23938,
      "audience": 335135
    }
  ]
};
