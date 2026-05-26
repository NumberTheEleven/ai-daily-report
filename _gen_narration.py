#!/usr/bin/env python3
"""Generate narration JSON for 2026-05-24."""
import json

narration = {
    "date": "2026-05-24",
    "title": "AI 日报 · 2026年5月24日",
    "total_duration_estimate": "约 13 分钟",
    "paragraphs": [
        {
            "type": "intro",
            "title": "开场：欢迎收听 AI 日报",
            "text": "各位好，欢迎收听 AI 日报，我是小A。今天是2026年5月24日，星期日。今天的信息量相当大，从特朗普推迟AI安全行政令，到DeepSeek宣布旗舰模型永久降价75%，再到黄仁勋说Nvidia找到了一个2000亿美元的全新市场——有太多值得聊的东西。我们还挑了十条来自AI圈和传统行业的大佬观点，以及本周GitHub上最火的开源项目。好，话不多说，先来一个30秒速览。"
        },
        {
            "type": "tldr",
            "title": "今日速览",
            "text": "今天的五大要点：第一，特朗普推迟签署AI安全审查行政令，理由是措辞太强硬、可能会挡住AI发展；第二，DeepSeek宣布旗舰模型永久降价75%，AI价格战进入新阶段；第三，黄仁勋说Nvidia找到了一个全新的2000亿美元CPU市场，专门为AI agent打造；第四，神秘AI公司Hark拿下7亿美元A轮融资，要做通用AI界面；第五，Spotify和环球音乐达成协议，允许用户用AI生成翻唱和混音——AI正在重塑音乐产业的规则。"
        },
        {
            "type": "section_header",
            "section": "headlines",
            "title": "头条要闻",
            "text": "好，接下来让我们深入看看今天的几条头条要闻。"
        },
        {
            "type": "article",
            "section": "headlines",
            "ref": "trump-ai-order",
            "index": 1,
            "title": "特朗普推迟签署 AI 安全行政令：不愿成为拦路虎",
            "text": "今天的第一条头条关乎AI监管。美国总统特朗普推迟签署一项原本要求AI模型在发布前接受政府安全审查的行政令，理由非常直白——他认为现有措辞可能会成为AI发展的障碍。这份被搁置的草案本将赋予政府在AI模型发布前进行安全评估的权力，但在最后一刻被叫停。为什么这件事重要？因为它反映了美国政府在AI监管上的一种微妙转向：从强监管转向自愿合作，最新版本已将强制审查改为企业自愿向政府分享模型信息。还有一个有趣的插曲：马斯克公开澄清不是他拦下来的，但外界普遍认为xAI等公司的快速扩张让他对任何政府审批制度都天然抵触。"
        },
        {
            "type": "article",
            "section": "headlines",
            "ref": "deepseek-discount",
            "index": 2,
            "title": "DeepSeek 旗舰模型永久降价 75%，价格战全面升级",
            "text": "第二条头条是一条让整个行业震动的消息。DeepSeek宣布对其旗舰AI模型实施永久性的75%降价，不是限时促销，是永久降价。这意味着API调用成本将断崖式下降。对那些基于大模型做应用开发的创业公司来说，这是巨大的利好——算力成本一直是最大的支出项。但反过来，这也给OpenAI、Anthropic等竞争对手施加了空前的定价压力。DeepSeek的策略很明确：用价格优势抢占市场份额，尤其是在亚洲和新兴市场。大模型的商品化速度比大多数人预想的要快得多，价格战一旦开打，受惠的最终还是开发者和用户。"
        },
        {
            "type": "article",
            "section": "headlines",
            "ref": "jensen-cpu-market",
            "index": 3,
            "title": "黄仁勋：Nvidia 发现 2000 亿美元的 AI Agent CPU 新市场",
            "text": "第三条头条来自Nvidia的掌门人黄仁勋。他公开表示Nvidia找到了一个全新的2000亿美元市场——专门为AI agent打造的CPU。黄仁勋的逻辑是这样的：未来的AI agent将不再只是聊天工具，它们会像人一样使用电脑、浏览网页、操作软件，而这需要一种全新架构的处理器。Nvidia正在从一家GPU公司转型为覆盖CPU、GPU、DPU的全栈计算平台。2000亿美元这个数字不是拍脑袋的——按他的估算，全球数据中心每年新增服务器中如果有一半是为AI agent优化的，市场规模就接近这个量级。这对Intel和AMD来说显然不是好消息。"
        },
        {
            "type": "article",
            "section": "headlines",
            "ref": "hark-funding",
            "index": 4,
            "title": "神秘 AI 公司 Hark 获 7 亿美元 A 轮融资，要做万能 AI 界面",
            "text": "第四条要闻，一家叫Hark的神秘AI公司宣布完成7亿美元的A轮融资。请注意，这是A轮，不是C轮、D轮——7亿美元的A轮在硅谷历史上极其罕见。Hark到底做什么？据公开信息，他们计划在今年夏天发布第一批多模态模型，目标是打造一个能与现有所有产品和服务互通的个人AI平台，之后还会推出专门为这个系统设计的硬件设备。Universal AI interface，翻译过来就是一个AI入口帮你搞定所有事情。但7亿美元也意味着投资人押上了重注，而Hark到现在还保持神秘，更让人好奇他们手里的底牌到底是什么。"
        },
        {
            "type": "article",
            "section": "headlines",
            "ref": "spotify-ai-covers",
            "index": 5,
            "title": "Spotify 与环球音乐联手：AI 翻唱和混音正式合法化",
            "text": "第五条头条，关乎AI和音乐的碰撞。Spotify和全球最大的音乐版权公司环球音乐集团达成了一项历史性协议：Spotify的付费用户将可以使用AI工具生成歌曲翻唱和混音，参与创作的艺人将获得收入分成。这件事为什么重要？因为它开创了一个先例——AI生成内容不再是版权灰色地带，而是被正式纳入了商业分账体系。此前音乐行业对AI的态度以警惕和抵制为主，但环球音乐选择了打不过就加入的策略。协议的关键在于艺人不是被迫参与而是有选择权，收入分配模式透明。这很可能是AI时代音乐版权管理的第一个范本。"
        },
        {
            "type": "transition",
            "title": "从新闻到观点",
            "text": "看完头条新闻，接下来换个角度，听听行业大佬们怎么说。"
        },
        {
            "type": "section_header",
            "section": "opinions",
            "title": "AI 观点 · AI 圈大佬",
            "text": "先来看看AI圈的几位大佬今天发表了什么观点。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-deepseek-price",
            "index": 1,
            "title": "DeepSeek 75% 永久降价：价格战还是清场？",
            "text": "DeepSeek宣布旗舰模型永久降价75%，这不仅是商业策略，更是一个行业信号。核心逻辑很清楚：大模型正在从技术稀缺品变成基础设施商品。当一个市场的头部玩家开始用价格而非技术指标来竞争时，说明技术差距已经在缩小。对开发者来说，调用成本断崖式下降是好事。但对二线模型厂商来说，这可能意味着生存空间被急剧压缩——75%的降幅不是让利，是清场。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-jensen-supermicro",
            "index": 2,
            "title": "黄仁勋敦促 Super Micro 加强合规：供应链的暗流",
            "text": "黄仁勋公开敦促Super Micro加强合规管理，背景是台湾方面对供应链合规的审查力度正在加大。这条新闻表面上是两家公司的对话，但深层含义是AI芯片供应链正在被地缘政治重新塑造。Nvidia不希望供应链上的任何一环因为合规问题变成瓶颈。在AI算力需求爆发的今天，供应链的稳定性比芯片设计本身更难把控。黄仁勋的这番表态，某种程度上也是在向市场传递信号：我们的供应链是可靠的。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-nvidia-cost",
            "index": 3,
            "title": "Nvidia 高管警告：AI 成本可能超过人工节省",
            "text": "Nvidia自己的高管发出了一个耐人寻味的警告：AI的实施成本可能超过它替代人工所节省的费用。这话从卖AI铲子的公司嘴里说出来，分量完全不同。它提醒我们一个被行业热潮掩盖的事实：AI不是免费的。训练成本、推理成本、集成成本、维护成本——这些加起来，对很多企业来说可能并不比雇人便宜。AI真正的价值不在于替代人，而在于做人做不到的事。这个观点值得每个在考虑引入AI的企业深思。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-musk-order",
            "index": 4,
            "title": "马斯克否认阻挠 AI 行政令：真相不重要，立场才重要",
            "text": "马斯克公开澄清特朗普的AI行政令不是他拦下来的。这个声明本身就很有意思——为什么需要专门澄清？因为外界默认的逻辑是：xAI正在快速扩张，马斯克有充分动机反对任何可能拖慢研发速度的政府审查。无论他是否真的出手干预，这个默认猜测本身就说明了一件事：当一家公司的商业利益和政府监管方向可能冲突时，外界会天然地怀疑它影响了政策。这对整个AI行业的公信力是一个提醒。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-jensen-cpu",
            "index": 5,
            "title": "2000 亿美元 CPU 市场：远见还是过度乐观？",
            "text": "黄仁勋说AI agent需要全新的CPU架构，并给出了2000亿美元的市场估算。这个预判背后的逻辑值得认真对待：如果未来的AI agent真的像人一样操作电脑，传统的x86架构确实不够高效。Nvidia有Grace CPU的经验积累，加上CUDA生态的锁定效应，切入这个市场是有备而来。但2000亿这个数字也需要打一个问号——它假设了AI agent的渗透速度比今天快得多，而技术普及往往比预期更慢。这是远见还是过度乐观，市场会给出答案。"
        },
        {
            "type": "transition",
            "title": "传统行业视角",
            "text": "接下来把目光转向传统行业的大佬们，看他们怎么看待这波AI浪潮。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-bezos-bubble",
            "index": 6,
            "title": "贝佐斯谈 AI 泡沫：即使真是泡沫，也不用害怕",
            "text": "亚马逊创始人贝佐斯回应了市场上越来越响的AI泡沫论调。他的核心观点是：即使AI真的是一场泡沫，也不用害怕——因为历史上每一次技术泡沫破裂后，沉淀下来的基础设施都推动了下一轮真正的变革。回想一下2000年的互联网泡沫，大量公司倒闭，但光纤网络、数据中心、电商习惯全都留下来了，为后来的AWS、Netflix、Uber铺好了路。贝佐斯的这个视角很亚马逊——关注基础设施，关注长期价值，不在意短期估值波动。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-dell-cto",
            "index": 7,
            "title": "Dell CTO：AI 跑太快，政府跟不上，监管思路要变",
            "text": "Dell的首席技术官John Roese说了一句大实话：AI发展的速度，政府永远跟不上。他的建议是与其针对具体技术做监管，不如关注长期愿景和原则。这个观点道出了AI治理的核心困境——你今天立法管的是聊天机器人，明天可能就需要管AI agent了，后天可能是具身智能。用具体技术指标来立法，注定是追着技术跑。Roese主张建立一套基于目标而非手段的监管框架，这对政策制定者来说是一个值得认真考虑的转变。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-honeywell-ceo",
            "index": 8,
            "title": "霍尼韦尔 CEO：真正的 AI 变革发生在工厂里",
            "text": "霍尼韦尔CEO在Bloomberg专访中谈了工业AI的愿景。他的核心洞察是：AI对传统工业的意义不在于降本增效这个老生常谈，而在于让原本无法实现的业务模式成为可能——预测性维护、自适应生产线、端到端的自动化供应链。霍尼韦尔作为百年工业巨头，他们的AI战略很务实：不追求通用人工智能，而是把AI嵌入到每一个传感器、每一个阀门、每一条流水线里。这种看不见的AI可能比聊天机器人产生更大的经济影响。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-ireland-tech",
            "index": 9,
            "title": "爱尔兰科技行业的 AI 阵痛：全球的缩影",
            "text": "爱尔兰一直是欧洲的科技中心，但AI带来的冲击正在显现——大量传统IT岗位面临缩减，而AI技能的需求又难以在短期内满足。这不是爱尔兰独有的问题，而是全球科技行业的缩影。核心矛盾在于：AI提高了生产力的下限，但也抬高了就业的门槛。以前会写代码就能找到不错的工作，现在需要懂模型训练、数据处理、AI安全——技能要求从单点变成了复合型。对政府来说，职业培训和教育改革的速度决定了这个转型有多痛。"
        },
        {
            "type": "article",
            "section": "opinions",
            "ref": "opinion-trump-voluntary",
            "index": 10,
            "title": "AI 安全从强制审查到自愿分享：监管思路的 U 型转弯",
            "text": "特朗普政府将AI安全行政令从强制审查改为自愿分享模式，这个转变背后的逻辑值得分析。一方面是产业界的强烈反对——科技公司普遍认为发布前审查会拖慢创新；另一方面，政府自己也意识到，要建立一支能高效审核AI模型的专家团队并不容易。但自愿分享模式也有明显问题：不分享的企业怎么办？有没有足够的激励机制让企业主动配合？这更像是一个过渡方案，真正的监管框架还需要立法层面的推进。"
        },
        {
            "type": "transition",
            "title": "短暂过渡",
            "text": "观点部分告一段落。接下来快速过一下工具和行业动态板块。"
        },
        {
            "type": "section_header",
            "section": "tools",
            "title": "工具与资源",
            "text": "来看看今天值得关注的工具和行业动态。"
        },
        {
            "type": "article",
            "section": "tools",
            "ref": "google-glasses",
            "index": 1,
            "title": "Google AI 眼镜上手体验：快成了，还差一点",
            "text": "TechCrunch的编辑试戴了Google最新的AI眼镜原型。这副眼镜运行Android XR系统，能实时在视野中叠加Gemini驱动的翻译、导航和信息提示。体验评价是几乎可以日常使用了——翻译的速度和准确度令人惊喜，但续航和重量还需要优化。AR眼镜这个品类喊了很多年，现在AI让它找到了真正的杀手场景：不只是显示信息，而是理解你所处的环境和语境。Google这一步如果走稳了，可能定义下一个计算平台的形态。"
        },
        {
            "type": "article",
            "section": "tools",
            "ref": "spotify-ai-podcast",
            "index": 2,
            "title": "Spotify 为播客加入 AI 问答和简报功能",
            "text": "Spotify宣布为播客加入AI驱动的问答和每日简报功能——用户可以根据兴趣生成定制化的每日或每周音频简报。对我们这个播客来说，未来的听众可能不只是听节目，而是可以和内容互动。当然这也引发一个问题：当AI可以帮你总结播客内容时，你还会完整听完每一期吗？内容消费的方式正在从订阅收听转向按需提取。"
        },
        {
            "type": "article",
            "section": "tools",
            "ref": "google-disregard",
            "index": 3,
            "title": "在 Google 搜索 disregard 这个词试试？",
            "text": "一个有趣的bug：Google搜索更新AI功能后，搜索disregard这个词会直接破坏搜索界面。这个离谱问题的背后是一个严肃的话题——Google正在全面AI化搜索结果，从AI Overview到AI Mode，传统搜索体验正在被重塑。TechCrunch甚至专门出了一篇文章推荐六款替代搜索引擎。当搜索这个行为本身被AI重构时，我们二十年来建立的关键词到链接的心智模型也在瓦解。"
        },
        {
            "type": "section_header",
            "section": "github",
            "title": "GitHub 趋势",
            "text": "好，进入大家期待的GitHub趋势板块。来看看本周哪些开源项目最受关注。"
        },
        {
            "type": "article",
            "section": "github",
            "ref": "gh-trending-1",
            "index": 1,
            "title": "第一名：last30days-skill — 2.6 万星",
            "text": "本周GitHub的冠军是last30days-skill，狂揽两万六千多颗星。它是一个AI agent技能，能跨Reddit、X、YouTube、Hacker News甚至Polymarket去做话题研究，然后生成结构化的摘要报告。项目用Python写成，在AI agent工具链中填补了一个重要空白——信息采集和综合。两万六千星的速度说明了一个趋势：开发者们正在疯狂地给AI agent加技能。"
        },
        {
            "type": "article",
            "section": "github",
            "ref": "gh-trending-2",
            "index": 2,
            "title": "第二名：deep-research-web-ui — 2182 星",
            "text": "第二名是deep-research-web-ui，一个支持DeepSeek R1的AI深度研究助手。它结合搜索引擎、网页抓取和大语言模型，对任何话题进行迭代式的深入研究。TypeScript写的，有漂亮的Web界面。这个项目的热度说明市场对AI驱动的深度研究有真实需求——不是简单的一问一答，而是像人类研究员一样层层深入。"
        },
        {
            "type": "article",
            "section": "github",
            "ref": "gh-trending-3",
            "index": 3,
            "title": "第三名：reddit-ai-trends — 839 星",
            "text": "第三名是reddit-ai-trends，用Python写的。它能扫描中英文AI相关的Reddit社区，用DeepSeek R1分析帖子、总结讨论、追踪趋势，自动生成每日热点排名，号称能在趋势变大之前就捕捉到信号。这个项目踩中了一个有趣的需求：在信息爆炸的时代，人们越来越需要工具帮他们从海量讨论中提取真正重要的信号。"
        },
        {
            "type": "section_header",
            "section": "leaderboard",
            "title": "LLM 排行榜",
            "text": "最后来看大模型排行榜。今天的数据有三组榜单，每组取前五名。"
        },
        {
            "type": "article",
            "section": "leaderboard",
            "ref": "lb-top-5",
            "index": 1,
            "title": "排行榜 Top 5 概览",
            "text": "今天三个榜单的前五名分数咬得非常紧。第一组榜首得分1502，第五名也有1489，整个前五名分差不到15分。第二组头名1567分，第三组榜首1306分。从分数的密集程度可以看出一个明显的趋势：第一梯队的大模型之间技术差距已经非常小了，竞争从谁能做出更好的模型变成了谁的价格更低、谁的生态更好、谁的服务更稳定。这和前面DeepSeek降价的新闻形成了完美呼应——模型能力的军备竞赛接近尾声，价格和体验的竞争刚刚开始。"
        },
        {
            "type": "outro",
            "title": "结束语",
            "text": "以上就是今天的AI日报全部内容。今天是2026年5月24日，星期天。我们聊了特朗普的AI行政令、DeepSeek的价格战、黄仁勋的2000亿赌注、Hark的神秘融资，还有Spotify的音乐AI协议。观点部分，贝佐斯说泡沫不可怕，Dell的CTO说政府追不上AI的速度，霍尼韦尔CEO认为真正的AI变革发生在工厂和生产线里。GitHub上最火的三个项目都在围绕AI agent做文章——信息采集、深度研究、趋势捕捉。感谢收听，我是小A，我们明天见。"
        }
    ]
}

output_path = "narration_output.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(narration, f, ensure_ascii=False, indent=2)
print(f"Written to {output_path} ({len(narration['paragraphs'])} paragraphs)")
