import re
from .utils import cleanText, convertHiraganaToHepburn, highlightHiraganaDifferences, clearTextPunctuationAndWhitespace

hiraganaCharRange = re.compile(r'[\u3040-\u309f\u30a0-\u30ff]')
timeStampsFormat = r'\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]'
timeStampsRange = re.compile(timeStampsFormat)
prefixRange = re.compile(r'\[[a-zA-Z]+:')
labelRange = re.compile(r'[词詞曲歌手制作人原唱]\s*[:∶：]')


def splitLrcTimeAndContent(lrcline: str) -> list[tuple[str, str]]:
    """
    分离歌词字符串的时间戳和内容
    """
    exclude = ["//"]
    matches = re.finditer(timeStampsFormat, lrcline)
    timestamps = []
    for match in matches:
        min_part = match.group(1)
        sec_part = match.group(2)
        ms_part = match.group(3) if match.group(3) else '000'  # 默认毫秒为000
        timestamps.append((min_part, sec_part, ms_part))
    # 将时间戳转换为统一格式 (分:秒.毫秒)
    formatted_timestamps = []
    for _min, sec, ms in timestamps:
        # 补零处理
        _min = _min.zfill(2)
        sec = sec.zfill(2)
        ms = ms.ljust(3, '0')[:3]  # 确保毫秒是3位
        formatted = f"{_min}:{sec}.{ms}"
        formatted_timestamps.append(formatted)
    # 提取歌词内容 (移除所有时间戳后的部分)
    content = re.sub(timeStampsFormat, '', lrcline).strip()
    contents = [content]
    if not content or content in exclude or " - " in content:
        return []
    elif " / " in content:
        contents = content.split(" / ")
    res = []
    for timestamp in formatted_timestamps:
        for content in contents:
            res.append((timestamp, content))
    return res


def splitLrcLines(lrclines: list) -> [list[str], list[tuple[str, str]], list[str]]:
    """
        将歌词列表拆分为三个部分：
        非歌词字幕主体部分： hideprefix + prefix
        歌词字幕主体部分： content 并使用lrc_sort排序
        非滚动字幕部分：invalid
        """
    hideprefix = []  # [al:朗朗]
    prefix = []
    content = []
    invalid = []  # 这是一行没有时间戳的歌词
    for line in lrclines:
        if line:
            line = cleanText(line)
            if bool(re.search(timeStampsRange, line)):
                ctlist = splitLrcTimeAndContent(line)
                for time, ctstr in ctlist:
                    if bool(re.search(labelRange, ctstr)):
                        prefix.append(f"[00:00.000]" + ctstr)
                    else:
                        content.append((time, ctstr))
            elif bool(re.search(prefixRange, line)):
                hideprefix.append(line)
            else:
                invalid.append(line)
    return hideprefix + prefix, content, invalid


def isJapaneseLyricsList(lrclist: list[tuple[str, str]]) -> bool:
    """
    使用是否包含平假名的方法，判断lrc_list是否为日语歌词字符串列表
    """
    _num = 0
    for _i, (_, line) in enumerate(lrclist):
        if bool(re.search(hiraganaCharRange, line)):
            _num += 1
            if _num > 2:
                return True
        elif _i > 15:
            return False
    return False


def lrclistsort(lrclist: list[tuple[str, str]]) -> list:
    """
    歌词列表排序
    """
    times = list(zip(*lrclist))[0]
    times = list(dict.fromkeys(times))
    nl = []
    for time in times:
        for item in lrclist:
            if time == item[0]:
                nl.append(item)
    return nl


def buildLyricsIndex(lrclist: list[tuple[str, str]]) -> str:
    """
    构建歌词索引
    """
    # print("buildLyricsIndex_lrclist", lrclist)
    _, _lyrics_list = zip(*lrclist)
    # print("buildLyricsIndex_lyrics_list", _lyrics_list)
    _lyrics_list = list(dict.fromkeys(_lyrics_list))
    _index_str_list = []
    for num, _lyrics_line in enumerate(_lyrics_list):
        _index = f"{num:03d}"
        _index_str_list.append(f"{_index}||{_lyrics_line}")
    return "\n".join(_index_str_list)


def parseLyricsIndex(bak, _index_str):
    """
    解析歌词索引
    """
    _index_dict = dict([_line.split("||") for _line in bak.split("\n")])
    _list = [_line for _line in _index_str.split("\n") if "||" in _line]
    _index_str_lines = _index_str.split("\n")
    _lenth = len(_list[0].split("||"))
    if _lenth == 2:
        _index_str_list = [_line.split("||") + [""] for _line in _list]
    else:
        _index_str_list = [_line.split("||") for _line in _list]
    # print("_index_str_list：", _index_str_list)
    _str_dict = {}
    for num, _line in enumerate(_index_str_list):
        _index, _kana, _trans = _line
        _jp_str = _index_dict[_index]
        _str_dict[_jp_str] = {"phonetic": _kana, "translation": _trans} if _trans else {"phonetic": _kana}
    return _str_dict


def integrateLyrics(_raw: str, _kana: str, _trans: str, _index: str, _bak: str):
    """
    整合歌词
    _raw: 日语歌词序列
    _kana: 歌词平假名注音序列
    _trans: 歌词翻译序列
    _index: AI注音翻译序列
    _bak: 备份序列
    """
    root = {}
    invalid = []

    prefix, _root, _invalid = splitLrcLines(_raw.split("\n"))
    invalid += _invalid
    _template = {"japanese": "", "translation": "", "phonetic": ""}
    for _time, _line in _root:
        _value1 = root.get(_time, _template)
        _value1.update({"japanese": _line})
        root[_time] = dict(_value1)
    if _index != _bak:
        _prefix, _root, _invalid = splitLrcLines(_trans.split("\n"))
        invalid += _invalid
        _list = [_line for _line in _index.split("\n") if "||" in _line]

        _lenth = len(_list[0].split("||"))
        if _lenth == 2:
            for _time, _line in _root:
                _value1 = root.get(_time, "")
                if _value1:
                    _value1.update({"translation": _line})
                    root[_time] = dict(_value1)

        _index_dict = parseLyricsIndex(_bak, _index)
        for _time, _dict in list(root.items()):
            _value1 = root.get(_time)
            _value1.update(_index_dict.get(_dict["japanese"], {}))
            root[_time] = _value1
    else:
        _list = ["phonetic", "translation"]
        _template = {"translation": "", "phonetic": ""}
        for num, item in enumerate([_kana, _trans]):
            if item:
                _prefix, _root, _invalid = splitLrcLines(item.split("\n"))
                # print(_prefix)
                # print(_root)
                # print(_invalid)
                invalid += _invalid
                for _time, _line in _root:
                    _value1 = root.get(_time, "")
                    if _value1:
                        _value1.update({_list[num]: _line})
                        root[_time] = dict(_value1)

    return prefix, root, invalid


def integrateLRC(prefix, root, sequence: list[str]):
    """
    整合歌词
    sequence =
    "hepburn"：罗马音注音
    "japanese"： 日语原文
    "phonetic"： 平假名注音
    "translation"： 翻译
    """
    lrc_lines_list = []
    for _line in list(dict.fromkeys(prefix)):
        if "[kana:" not in _line:
            lrc_lines_list.append(_line)
    for time, _dict in sorted(root.items()):
        _time = f"[{time}]"
        _keys = list(_dict.keys())
        for _sort in sequence:
            if (_sort == "hepburn") and _dict["phonetic"]:
                lrc_lines_list.append(_time + convertHiraganaToHepburn(_dict["phonetic"]))
            elif (_sort == "phonetic") and _dict["phonetic"]:
                jsp_str = clearTextPunctuationAndWhitespace(_dict["japanese"])
                pho_str = clearTextPunctuationAndWhitespace(_dict["phonetic"])
                if jsp_str == pho_str:
                    continue
                _res = highlightHiraganaDifferences(jsp_str, pho_str)
                lrc_lines_list.append(_time + _res)
            elif (_sort in _keys) and _dict[_sort]:
                lrc_lines_list.append(_time + _dict[_sort])
    return lrc_lines_list


if __name__ == "__main__":
    raw = """[ti:Dream with You (《LoveLive!虹咲学园学园偶像同好会》TV动画第1集插曲)]
[ar:大西亜玖璃 (おおにし あぐり)]
[al:Dream with You / Poppin' Up! / DIVE！]
[by:]
[offset:0]
[kana:1おお1にし1あ1ぐ1り1し1きょく1へん1きょく1と1た1ひと1り1い1き1そら1む1つよ1ねが1いま1たか1たか1かく1おく1め1ば1き1も1み1じ1しん1も1わたし1せ1なか1お1つな1て1ぬく1むね1ゆう1き1ある1だ1み1らい1つづ1はじ1ゆめ1さ1ひかり1こと1ば1た1うた1の1とど1み1な1みち1ゆ1ひ1ざ1なん2きょう1すこ1ちが1み1まよ1か1だ1い1さき1ゆう1き1て1かな1あざ1そ1たく1さん1き1ぼう1かさ1あたら1ゆめ1お1わたし1み1け1しき1ま1やさ1かぜ1わたし1つつ1あふ1おも2あす1つな1つな1と1た1ひと1り1い1き1そら1む1ある1だ1み1らい1つづ1はじ1ゆめ1さ1ひかり1こと1ば1た1うた1の1とど]
[00:00.00]Dream with You - 大西亜玖璃 (おおにし あぐり)
[00:00.70]词：Ayaka Miyake
[00:00.77]曲：mitsuyuki miyake/Carlos K.
[00:00.92]编曲：mitsuyuki miyake/Carlos K.
[00:01.16]飛び立てる dreaming sky
[00:04.63]一人じゃないから
[00:08.09]どこまでも 行ける気がするよ
[00:12.46]空の向こう
[00:15.82]強く 願う 今
[00:22.83]高く 高く ほら
[00:30.90]ずっと隠してたの ココロの奥
[00:37.25]芽生えてた気持ちを
[00:40.79]見ないフリして
[00:44.87]自信持てなくってうつむいてた
[00:51.31]そんな私の背中 押してくれたね
[00:58.54]繋いだ手 その温もりが
[01:05.15]胸いっぱいの勇気をくれたから
[01:13.40]歩き出そう dreaming way
[01:16.90]未来へと続く
[01:20.45]始まったばかりの夢から射す光
[01:27.56]トキめくよ dreaming light
[01:30.98]言葉じゃ足りないから
[01:34.62]歌に乗せるんだ
[01:37.36]あなたに届いてほしいよ
[01:41.61]Beating my heart
[01:50.31]いつも見慣れた道
[01:53.75]揺れる日差し
[01:56.74]何だか今日は少し
[02:00.12]違って見えるよ
[02:03.92]迷わずに 駆け出してくの
[02:10.48]行く先を 勇気で照らすから
[02:18.71]叶えたい dream with you
[02:22.23]鮮やかに染まる
[02:25.72]沢山の希望を重ねた 新しい夢
[02:32.85]追いかけよう dreaming light
[02:36.31]まっすぐ私らしく
[02:39.91]見せたい景色があるんだ
[02:44.25]待っててね きっと
[02:47.07]Make a promise
[03:02.69]優しい風が 私を包むから
[03:08.53]Ah あったかいね
[03:10.47]溢れて もう とめどない思い
[03:14.78]明日へ 繋いで 繋いで
[03:20.51]飛び立てる dreaming sky
[03:23.96]一人じゃないから
[03:27.50]どこまでも 行ける気がするよ
[03:31.93]空の向こう
[03:34.67]歩き出そう dreaming way
[03:38.04]未来へと続く
[03:41.56]始まったばかりの夢から射す光
[03:48.63]トキめくよ dreaming light
[03:52.23]言葉じゃ足りないから
[03:55.75]歌に乗せるんだ
[03:58.42]あなたに届いてほしいよ
[04:02.79]Beating my heart"""
    kana = ""
    trans = """[ti:Dream with You (《LoveLive!虹咲学园学园偶像同好会》TV动画第1集插曲)]
[ar:大西亜玖璃 (おおにし あぐり)]
[al:Dream with You / Poppin' Up! / DIVE！]
[by:]
[offset:0]
[kana:1おお1にし1あ1ぐ1り1し1きょく1へん1きょく1と1た1ひと1り1い1き1そら1む1つよ1ねが1いま1たか1たか1かく1おく1め1ば1き1も1み1じ1しん1も1わたし1せ1なか1お1つな1て1ぬく1むね1ゆう1き1ある1だ1み1らい1つづ1はじ1ゆめ1さ1ひかり1こと1ば1た1うた1の1とど1み1な1みち1ゆ1ひ1ざ1なん2きょう1すこ1ちが1み1まよ1か1だ1い1さき1ゆう1き1て1かな1あざ1そ1たく1さん1き1ぼう1かさ1あたら1ゆめ1お1わたし1み1け1しき1ま1やさ1かぜ1わたし1つつ1あふ1おも2あす1つな1つな1と1た1ひと1り1い1き1そら1む1ある1だ1み1らい1つづ1はじ1ゆめ1さ1ひかり1こと1ば1た1うた1の1とど]
[00:00.00]//
[00:00.70]//
[00:00.77]//
[00:00.92]//
[00:01.16]飞向梦想的天空
[00:04.63]我不再是孤身一人
[00:08.09]仿佛可以去往任何地方
[00:12.46]向着天空的彼方
[00:15.82]此刻心中有个强烈的心愿
[00:22.83]愿能高高地 高高地展翅飞翔
[00:30.90]一直隐藏在内心深处
[00:37.25]对悄然间萌生的感情
[00:40.79]我总是装作视若无睹
[00:44.87]没有自信的我 陷入失落沮丧之中
[00:51.31]是你一直在身后默默鼓舞我前行
[00:58.54]紧紧相牵的手心 传来的温度
[01:05.15]令我心中充满了无尽的勇气
[01:13.40]前往梦想的道路
[01:16.90]那延伸向未来的道路
[01:20.45]才刚刚起航的梦想放射出光芒
[01:27.56]那是令人悸动不已的梦想之光
[01:30.98]单凭言语不足以表达
[01:34.62]所以要借歌声来传达
[01:37.36]希望你能听见我的心声
[01:41.61]//
[01:50.31]早已熟稔的道路上
[01:53.75]摇曳着斑驳的碎阳
[01:56.74]但是今天总感觉
[02:00.12]与往日有些不同
[02:03.92]坚定无惘地奔向前方
[02:10.48]勇气会照亮我的去向
[02:18.71]想和你一起实现梦想
[02:22.23]染上鲜明的色彩
[02:25.72]无数希望交织成全新的梦想
[02:32.85]一同去追逐梦想的光芒
[02:36.31]以自己的方式勇往直前
[02:39.91]想要让你看到那片风景
[02:44.25]请再等一等我 我一定会做到
[02:47.07]我向你保证
[03:02.69]温柔的清风环绕在我四周
[03:08.53]Ah 好温暖
[03:10.47]源源不断的情感 泉涌而出
[03:14.78]与明天紧紧地相连在一起
[03:20.51]飞向梦想的天空
[03:23.96]我不再是孤身一人
[03:27.50]仿佛可以去往任何地方
[03:31.93]向着天空的彼方
[03:34.67]前往梦想的道路
[03:38.04]那延伸向未来的道路
[03:41.56]才刚刚起航的梦想放射出光芒
[03:48.63]那是令人悸动不已的梦想之光
[03:52.23]单凭言语不足以表达
[03:55.75]所以要借歌声来传达
[03:58.42]希望你能听见我的心声
[04:02.79]//"""
    bak = """000||飛び立てる dreaming sky
001||一人じゃないから
002||どこまでも 行ける気がするよ
003||空の向こう
004||強く 願う 今
005||高く 高く ほら
006||ずっと隠してたの ココロの奥
007||芽生えてた気持ちを
008||見ないフリして
009||自信持てなくってうつむいてた
010||そんな私の背中 押してくれたね
011||繋いだ手 その温もりが
012||胸いっぱいの勇気をくれたから
013||歩き出そう dreaming way
014||未来へと続く
015||始まったばかりの夢から射す光
016||トキめくよ dreaming light
017||言葉じゃ足りないから
018||歌に乗せるんだ
019||あなたに届いてほしいよ
020||Beating my heart
021||いつも見慣れた道
022||揺れる日差し
023||何だか今日は少し
024||違って見えるよ
025||迷わずに 駆け出してくの
026||行く先を 勇気で照らすから
027||叶えたい dream with you
028||鮮やかに染まる
029||沢山の希望を重ねた 新しい夢
030||追いかけよう dreaming light
031||まっすぐ私らしく
032||見せたい景色があるんだ
033||待っててね きっと
034||Make a promise
035||優しい風が 私を包むから
036||Ah あったかいね
037||溢れて もう とめどない思い
038||明日へ 繋いで 繋いで"""
    index = """000||とびたてる dreaming sky||展翅高飞吧 dreaming sky
001||ひとりじゃないから||因为你并非孤身一人
002||どこまでも いけるきがするよ||感觉无论何处 都能抵达
003||そらのむこう||在天空的彼端
004||つよく ねがう いま||强烈地 祈愿着 此刻
005||たかく たかく ほら||高高地 高高地 看吧
006||ずっとかくしてたの ココロのおく||那一直深藏在 心底深处的
007||めばえてたきもちを||已然萌芽的心意
008||みないフリして||却装作视而不见
009||じしんもてなくってうつむいてた||因缺乏自信 而垂首低眉
010||そんなわたしのせなか おしてくれたね||是你 轻推了 那样我的后背
011||つないだて そのぬくもりが||相牵的手 那份温暖
012||むねいっぱいのゆうきをくれたから||给予了我满心满怀的勇气
013||あるきだそう dreaming way||迈步前行吧 dreaming way
014||みらいへとつづく||它通往未来
015||はじまったばかりのゆめからさすひかり||那从刚刚开始的梦想中 透出的光芒
016||トキめくよ dreaming light||令人心动不已啊 dreaming light
017||ことばじゃたりないから||因为言语已不足以表达
018||うたにのせるんだ||就让它乘上歌声
019||あなたにとどいてほしいよ||希望它能传达给你
020||Beating my heart||Beating my heart
021||いつもみなれたみち||那条早已看惯的道路
022||ゆれるひざし||摇曳的日光
023||なんだかきょうはすこし||总觉得今日看来
024||ちがってみえるよ||似乎有些不同
025||まよわずに かけだしてくの||毫不迟疑地 飞奔而出吧
026||ゆくさきを ゆうきでてらすから||因为我会用勇气 照亮前方
027||かなえたい dream with you||想要实现它啊 dream with you
028||あざやかにそまる||渲染得如此鲜明
029||たくさんのきぼうをかさねた あたらしいゆめ||那叠加了众多希望的 崭新的梦想
030||おいかけよう dreaming light||去追寻吧 dreaming light
031||まっすぐわたしらしく||就这样坦率地 以我的方式
032||みせたいけしきがあるんだ||因为有想让你看见的风景
033||まっててね きっと||请等着我吧 一定
034||Make a promise||Make a promise
035||やさしいかぜが わたしをつつむから||因为温柔的风 将我拥入怀中
036||Ah あったかいね||Ah 如此温暖
037||あふれて もう とめどないおもい||满溢而出 已然 无法抑制的思念
038||あしたへ つないで つないで||向着明天 不断传递 传递"""
    prefix, root, invalid = integrateLyrics(raw, kana, trans, index, bak)
    sequence = ["japanese", "hepburn", "translation"]
    print(integrateLRC(prefix, root, sequence))