import traceback
import jaconv
import re

_special_cases = {
    'aa': 'ああ', 'ii': 'いい', 'uu': 'うう',
    'ee': 'ええ', 'oo': 'おお',
    'ou': 'おう', 'ei': 'えい',
}
_replacements = {
    'ti': 'chi',
    'tu': 'tsu',
    'si': 'shi',
    'zi': 'ji',
    'di': 'ji',  # 近似处理
    'du': 'zu',  # 近似处理
}


def preprocess_romaji_for_conversion(text):
    """
    预处理罗马字文本，准备转换

    Args:
        text: 包含空格的罗马字文本

    Returns:
        适合jaconv转换的格式
    """
    # 移除音节间的空格，将罗马字连起来
    text_no_spaces = text.replace(" ", "")
    # 处理特殊字符和标点
    # 将连字符转换为长音符号
    text_no_spaces = re.sub(r'([aiueo])\1+', r'\1ー', text_no_spaces)  # 重复元音变长音
    # 处理拨音（n）
    text_no_spaces = re.sub(r'n(?![aiueoy])', 'ん', text_no_spaces)
    text_no_spaces = re.sub(r'n(?=y)', 'ん', text_no_spaces)
    # 标准化罗马字表示
    # 将 ti -> chi, tu -> tsu, si -> shi 等
    for old, new in _replacements.items():
        text_no_spaces = text_no_spaces.replace(old, new)

    return text_no_spaces


def romaji2Hiragana(text):
    """
    改进版：将罗马字转换为平假名，处理更复杂的输入
    """
    if not text.strip():
        return ""
    try:
        # 先处理特殊情况
        for romaji, kana in _special_cases.items():
            text = text.replace(romaji, kana)
        # 预处理文本
        processed_text = preprocess_romaji_for_conversion(text)
        # 使用jaconv转换
        hiragana = jaconv.alphabet2kana(processed_text)
        # 后处理：修正可能的转换问题
        hiragana = re.sub(r'([あいうえおか-もやゆよら-ろわをん])\1+', r'\1ー', hiragana)
        return hiragana
    except Exception as e:
        traceback.format_exc()
        print(f"转换错误: {e}, 文本: {text}")
        return ""


if __name__ == "__main__":
    # 罗马字字符串转化为平假名字符串
    sample_lrc = "ki mi ga mo tte ki ta ma n ga"
    hiragana = romaji2Hiragana(sample_lrc)
    print(hiragana)
