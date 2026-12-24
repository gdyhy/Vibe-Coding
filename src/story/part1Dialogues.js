export const CHAPTERS = ['汴京春晓', '汴河漕运', '虹桥盛景', '城门内外', '市井繁华'];

export const PART1_ZONES = [
  { id: '1A', name: '疏林浅汊', min: 146, max: 185 },
  { id: '1B', name: '东郊茅舍', min: 128, max: 146 },
  { id: '1C', name: '驮炭驴队与溪桥', min: 104, max: 128 },
  { id: '1D', name: '郊村路市与小酒铺', min: 85, max: 104 },
];

export const PART1_NPCS = [
  {
    id: 'elder_farmer', name: '柳老丈', model: 'NPC_VillageElder', x: 176, z: -1.3,
    lines: [
      {
        text: '客官，且住脚！那边草色虽好，底下却是条浅汊。昨夜一阵雨，水把脚印儿都漫了。',
        npcGesture: 'bow', playerGesture: 'bow', choice: '多谢老丈。往东京城里，打哪边走？',
      },
      {
        text: '顺着这条土路往西。见了几间茅舍，便到了东郊村。再往前过座木桥，闻得酒香，路就宽啦。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '天才麻麻亮，路上怎的已有车辙？',
      },
      {
        text: '头一拨是送菜的。城里人早起吃一碗热汤饼，那几茎青菜，三更天就得从地里拔出来哩。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '老丈也在此候人么？',
      },
      {
        text: '候我那小孙儿。他替娘送柳条去了，答应给我捎个炊饼。你若见井旁有个小娘子，烦问一声，饼可曾买得？',
        npcGesture: 'farewell', playerGesture: 'farewell', choice: '记下了。老丈少待，我这便去问。',
      },
    ],
  },
  {
    id: 'hanfu_lady', name: '柳二娘', model: 'NPC_HanfuLady', x: 139, z: 1.5,
    lines: [
      {
        text: '行路的客官，吃碗水么？井里刚提上来的，凉得很。我这厢有滚过的熟水，且暖暖肚肠。',
        npcGesture: 'bow', playerGesture: 'bow', choice: '叨扰了。林边老丈托我问一声炊饼的事。',
      },
      {
        text: '瞧我爹爹，旁的都忘了，独记得那张饼！孩子早从田埂上抄近道回去啦，还给他添了芝麻。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '方才听说送柳条，莫非城里也缺柳树？',
      },
      {
        text: '清明时节，家家门上插柳。城里铺席多，哪好都去折街边的树？咱们剪些新枝，扎成小把儿，正好换几个钱。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '这一把嫩柳，倒也养活一家人。',
      },
      {
        text: '可不是么！客官若往溪桥去，听见铜铃响，便让驮炭的先过。桥窄，驴儿一拧性子，谁也走不成。',
        npcGesture: 'farewell', playerGesture: 'farewell', choice: '多谢二娘指点，告辞了。',
      },
    ],
  },
  {
    id: 'charcoal_driver', name: '石书生', model: 'NPC_Scholar', x: 120, z: -1.55,
    lines: [
      {
        text: '这位兄台请了！小生石子敬，正要过桥往汴京赴考，却见前头驴队正往桥上赶。',
        npcGesture: 'bow', playerGesture: 'bow', choice: '石兄有礼。这溪桥窄，莫非也要等驴队先过？',
      },
      {
        text: '头两驮送桥西酒铺，余下的才进城。前日掌柜捎话来，明说要硬炭，烧得久，还少烟。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '春日和暖，怎还用得许多炭？',
      },
      {
        text: '你道只是烘手的？酒要烫，茶要煎，那一锅羊肉从五更炖到日头高，灶底下断不得火。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '驴背上两只筐，一边轻了可怎么好？',
      },
      {
        text: '有眼力！上桥前先掂一掂，轻的那头添几块。宁可老汉多弯一回腰，莫教小灰在桥心打个趔趄。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '我且让开，您先牵它过桥。',
      },
      {
        text: '借光，借光！过桥认准那面酒旗，向九娘讨碗热汤。只说小生随后就到，教她留一盏姜茶。',
        npcGesture: 'farewell', playerGesture: 'farewell', choice: '一定把话带到。石兄慢行！',
      },
    ],
  },
  {
    id: 'tavern_keeper', name: '村店掌柜娘子·九娘', model: 'NPC_RedDressLady', x: 94, z: 1.4,
    lines: [
      {
        text: '客官里边坐！新蒸的馒头，热腾腾的羊汤。若还要赶路，吃盏姜茶也使得。',
        npcGesture: 'bow', playerGesture: 'bow', choice: '先替桥边石伯讨一碗汤，他的炭就到了。',
      },
      {
        text: '早给他留在灶边了，连葱花也没搁。他那口牙呀，偏吃不得葱白。客官从东边来，可见插柳的人家？',
        npcGesture: 'talk', playerGesture: 'reply', choice: '见了。井边二娘还请我吃了碗熟水。',
      },
      {
        text: '我门前这把柳便是她家的。清早那孩子拿来，攥着钱跑得飞快，说要趁炊饼还热，送去孝敬外翁。',
        npcGesture: 'talk', playerGesture: 'reply', choice: '原来是这般！再往西，便是汴河了么？',
      },
      {
        text: '往西走，听得橹声、号子声，便近河了。那里的船，有的从江南来，舱里装着新米，船头还养着鸡呢！',
        npcGesture: 'talk', playerGesture: 'reply', choice: '听九娘一说，倒想去河岸瞧瞧。',
      },
      {
        text: '且把这一盏吃尽再走。春风一吹，河上雾散，站在岸边望过去，满眼都是帆樯。那才是咱东京的好景致！',
        npcGesture: 'farewell', playerGesture: 'farewell', choice: '谢过九娘。待我沿河看罢，再来吃茶。',
      },
    ],
  },
];
