import opencc
import re
import pykakasi
_kks = pykakasi.kakasi()


def isContainTraditionalChinese(text: str) -> bool:
    """判断字符串是否包含繁体字"""
    converter = opencc.OpenCC('t2s')
    return converter.convert(text) != text


def convertKatakanaToHiragana(katakana: str) -> str:
    """将片假名转换为平假名"""
    hiragana = []
    for char in katakana:
        # 片假名和平假名的Unicode码相差96
        if 'ァ' <= char <= 'ヺ':
            hiragana.append(chr(ord(char) - 96))
        else:
            hiragana.append(char)
    return ''.join(hiragana)


def convertHiraganaToHepburn(hiragana: str) -> str:
    """
    简单平假名到罗马音映射，保留非日文字符
    """
    # 基本平假名到罗马音映射表
    hiragana_map = {
        'あ': 'a', 'い': 'i', 'う': 'u', 'え': 'e', 'お': 'o',
        'か': 'ka', 'き': 'ki', 'く': 'ku', 'け': 'ke', 'こ': 'ko',
        'さ': 'sa', 'し': 'shi', 'す': 'su', 'せ': 'se', 'そ': 'so',
        'た': 'ta', 'ち': 'chi', 'つ': 'tsu', 'て': 'te', 'と': 'to',
        'な': 'na', 'に': 'ni', 'ぬ': 'nu', 'ね': 'ne', 'の': 'no',
        'は': 'ha', 'ひ': 'hi', 'ふ': 'fu', 'へ': 'he', 'ほ': 'ho',
        'ま': 'ma', 'み': 'mi', 'む': 'mu', 'め': 'me', 'も': 'mo',
        'や': 'ya', 'ゆ': 'yu', 'よ': 'yo',
        'ら': 'ra', 'り': 'ri', 'る': 'ru', 'れ': 're', 'ろ': 'ro',
        'わ': 'wa', 'を': 'wo', 'ん': 'n',
        'が': 'ga', 'ぎ': 'gi', 'ぐ': 'gu', 'げ': 'ge', 'ご': 'go',
        'ざ': 'za', 'じ': 'ji', 'ず': 'zu', 'ぜ': 'ze', 'ぞ': 'zo',
        'だ': 'da', 'ぢ': 'ji', 'づ': 'zu', 'で': 'de', 'ど': 'do',
        'ば': 'ba', 'び': 'bi', 'ぶ': 'bu', 'べ': 'be', 'ぼ': 'bo',
        'ぱ': 'pa', 'ぴ': 'pi', 'ぷ': 'pu', 'ぺ': 'pe', 'ぽ': 'po',
        'きゃ': 'kya', 'きゅ': 'kyu', 'きょ': 'kyo',
        'しゃ': 'sha', 'しゅ': 'shu', 'しょ': 'sho',
        'ちゃ': 'cha', 'ちゅ': 'chu', 'ちょ': 'cho',
        'にゃ': 'nya', 'にゅ': 'nyu', 'にょ': 'nyo',
        'ひゃ': 'hya', 'ひゅ': 'hyu', 'ひょ': 'hyo',
        'みゃ': 'mya', 'みゅ': 'myu', 'みょ': 'myo',
        'りゃ': 'rya', 'りゅ': 'ryu', 'りょ': 'ryo',
        'ぎゃ': 'gya', 'ぎゅ': 'gyu', 'ぎょ': 'gyo',
        'じゃ': 'ja', 'じゅ': 'ju', 'じょ': 'jo',
        'びゃ': 'bya', 'びゅ': 'byu', 'びょ': 'byo',
        'ぴゃ': 'pya', 'ぴゅ': 'pyu', 'ぴょ': 'pyo',
    }

    result = []
    i = 0
    _temp = ""
    _str = ""
    while i < len(hiragana):
        char = hiragana[i]

        # 检查是否为平假名
        if '\u3040' <= char <= '\u309F':
            # 检查是否是小写ゃゅょぁぃぅぇぉ
            small_kana = {'ゃ', 'ゅ', 'ょ', 'ぁ', 'ぃ', 'ぅ', 'ぇ', 'ぉ'}

            if i + 1 < len(hiragana) and hiragana[i + 1] in small_kana:
                # 处理拗音
                combined = char + hiragana[i + 1]
                if combined in hiragana_map:
                    result.append(hiragana_map[combined])
                    i += 2
                    continue
                else:
                    # 如果没有对应的拗音映射，分开处理
                    result.append(hiragana_map.get(char, char))
                    i += 1
                    continue
            elif char == 'っ' and i + 1 < len(hiragana):
                # 处理促音（小つ）
                next_char = hiragana[i + 1]
                if '\u3040' <= next_char <= '\u309F':
                    # 下一个字符也是平假名
                    _temp = hiragana_map.get(next_char, next_char)[0]
                    i += 1
                    continue
            elif char == "ん":
                result[-1] = result[-1] + "n"
                i += 1
                continue
            # 单字符映射
            char = hiragana_map.get(char)
            if _temp:
                char = _temp + char
                _temp = ""
            if _str:
                result.append(_str)
                _str = ""
            result.append(char)
            i += 1
        else:
            _str += char
            i += 1
    if _str:
        result.append(_str)
    res = ' '.join(result)
    while "  " in res:
        res = res.replace("  ", " ")
    return res


def highlightHiraganaDifferences(japaneseStr: str, hiraganaStr: str) -> str:
    """
    比对日语原文字符串与其平假名注音字符串，将注音字符串中不同的部分用[]括起来进行强调注释
    japaneseStr: str 日语原文 字符串
    hiraganaStr: str 平假名 字符串
    return: str []括起来进行强调注释的平假名字符串
    """
    # 初始化矩阵
    _m = len(japaneseStr)
    _n = len(hiraganaStr)
    dp = [[0] * (_n + 1) for _ in range(_m + 1)]
    # 填充矩阵
    for _i in range(_m + 1):
        for _j in range(_n + 1):
            if _i == 0 or _j == 0:
                dp[_i][_j] = _i + _j
            elif japaneseStr[_i - 1] == hiraganaStr[_j - 1]:
                dp[_i][_j] = dp[_i - 1][_j - 1]
            else:
                dp[_i][_j] = 1 + min(dp[_i - 1][_j], dp[_i][_j - 1])
    # 回溯找出对齐方式
    _i, _j = _m, _n
    align1 = []
    _kanji = False
    while _i > 0 or _j > 0:
        if _i > 0 and _j > 0 and japaneseStr[_i - 1] == hiraganaStr[_j - 1]:
            align1.append(japaneseStr[_i - 1])
            _i -= 1
            _j -= 1
        elif _i > 0 and (_j == 0 or dp[_i - 1][_j] < dp[_i][_j - 1]):
            if _kanji:
                align1.append("[")
                _kanji = False
            _i -= 1
        else:
            if _kanji:
                align1.append(hiraganaStr[_j - 1])
            else:
                _kanji = True
                align1.append(hiraganaStr[_j - 1] + "]")
            _j -= 1
    return ''.join(reversed(align1))


def cleanText(text: str) -> str:
    """
    清理文本中的特殊字符和多余空格。
    具体包括：将非断空格（\xa0）和全角空格（\u3000）替换为空格，
    然后将多个连续空白字符合并为单个空格并去除首尾空格。
    """
    punctuation_pattern = '\xa0\u3000'
    text = re.sub(punctuation_pattern, ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def clearTextPunctuationAndWhitespace(text: str) -> str:
    """
    移除文本中所有的标点符号和空白字符,并小写
    """
    punctuation_pattern = r'[，。！？；：“”‘’（）~【】＜＞「」、\.,!?;:"\'\(\)\[\]\{\}]'
    text = re.sub(punctuation_pattern, '', text)
    text = re.sub(r'\s+', '', text).strip()
    return text.lower()
