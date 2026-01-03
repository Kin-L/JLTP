import re
from pathlib import Path
import json
import traceback
import requests
import hashlib
import time
import base64
import random
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from fuzzywuzzy import fuzz
from typing import Optional, Dict, List
import mutagen
from mutagen.id3 import ID3, USLT
from mutagen.flac import FLAC
_user_Agent = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/"
               "537.36 (KHTML, like Gecko) Chrome/110.0.0.0 "
               "Safari/537.36")


# 歌词搜索提供商枚举
class LyricsSearchProvider:
    QQ = "QQ"
    Kugou = "Kugou"
    Netease = "Netease"


# 歌词搜索结果模型（增强版）
class LyricsSearchResult:
    def __init__(self):
        self.provider = None
        self.raw = ""
        self.title = None
        self.artists = []
        self.album = None
        self.duration = None
        self.match_percentage = -1
        self.translation = ""
        self.transliteration = ""
        self.has_timestamps = False
        self.has_translation = False
        self.has_romalization = False
        self.score = 0  # 综合评分


# QQ音乐歌词搜索器（整合test2.py的功能）
class QQMusicLyricsSearcher:
    def __init__(self):
        self.headers = {
            "User-Agent": _user_Agent,
            "Referer": "https://y.qq.com/"
        }
        self.search_api = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp"
        self.lyrics_api = "https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg"

    @staticmethod
    def _get_signature(song_mid):
        """生成QQ音乐歌词接口签名"""
        timestamp = str(int(time.time() * 1000))
        secret_key = "QMusic"
        sign_str = f"music.qq.com{song_mid}{timestamp}{secret_key}"
        return hashlib.md5(sign_str.encode()).hexdigest().upper()

    def search_song(self, title, artist):
        """搜索歌曲获取songmid"""
        params = {
            "w": f"{title} {artist}",
            "p": 1,
            "n": 5,
            "format": "json",
            "platform": "jqminiframe.json",
            "t": 0,
            "aggr": 1,
            "cr": 1,
            "lossless": 0
        }

        response = requests.get(self.search_api, params=params, headers=self.headers)
        _result = json.loads(response.text.strip('callback()'))

        if _result.get("code") == 0 and _result.get("data", {}).get("song", {}).get("list"):
            return _result["data"]["song"]["list"][0]["songmid"]
        return None

    def get_lyrics(self, title, artist):
        """获取歌词（LRC格式）"""
        song_mid = self.search_song(title, artist)
        if not song_mid:
            return None

        timestamp = str(int(time.time() * 1000))
        sign = self._get_signature(song_mid)

        params = {
            "songmid": song_mid,
            "g_tk": "5381",
            "loginUin": "0",
            "hostUin": "0",
            "format": "json",
            "inCharset": "utf8",
            "outCharset": "utf-8",
            "notice": "0",
            "platform": "yqq.json",
            "needNewCode": "0",
            "timestamp": timestamp,
            "sign": sign
        }

        response = requests.get(self.lyrics_api, params=params, headers=self.headers)
        _result = json.loads(response.text)
        # print("QQ音乐：", result)
        if _result.get("code") == 0:
            try:
                lyrics = base64.b64decode(_result["lyric"]).decode('utf-8')
            except:
                lyrics = _result.get("lyric", "")

            translation = ""
            if _result.get("trans"):
                try:
                    translation = base64.b64decode(_result["trans"]).decode('utf-8')
                except:
                    translation = _result.get("trans", "")

            return {
                "original": lyrics,
                "translation": translation,
                "provider": "QQ音乐"
            }
        return None


# 网易云音乐歌词搜索器（整合test2.py的功能）
class NetEaseMusicLyricsSearcher:
    def __init__(self):
        self.headers = {
            "User-Agent": _user_Agent,
            "Referer": "https://music.163.com/"
        }
        self.search_api = "https://music.163.com/api/search/get"
        self.lyrics_api = "https://music.163.com/api/song/lyric"

    @staticmethod
    def _aes_encrypt(text, key):
        """AES加密"""
        iv = "0102030405060708"
        cipher = AES.new(key.encode(), AES.MODE_CBC, iv.encode())
        padded_text = pad(text.encode(), AES.block_size)
        return cipher.encrypt(padded_text).hex()

    def _encrypt_params(self, params):
        """网易云参数加密"""
        secret = "0CoJUm6Qyw8W8jud"
        params_str = json.dumps(params)
        enc1 = self._aes_encrypt(params_str, secret)
        enc2 = self._aes_encrypt(enc1, "".join(random.sample("abcdefghijklmnopqrstuvwxyz", 16)))
        return enc2

    def search_song(self, title, artist):
        """搜索歌曲获取歌曲ID"""
        params = {
            "s": f"{title} {artist}",
            "type": 1,
            "limit": 5,
            "offset": 0
        }

        response = requests.get(
            self.search_api,
            params=params,
            headers=self.headers
        )
        _result = json.loads(response.text)

        if _result.get("code") == 200 and _result.get("result", {}).get("songs"):
            return _result["result"]["songs"][0]["id"]
        return None

    def get_lyrics(self, title, artist):
        """获取歌词（LRC格式）"""
        song_id = self.search_song(title, artist)
        if not song_id:
            return None

        params = {
            "id": song_id,
            "rv": -1,
            "yv": -1,
            "lv": -1,
            "kv": -1,
            "tv": -1
        }

        response = requests.get(
            self.lyrics_api,
            params=params,
            headers=self.headers
        )
        _result = json.loads(response.text)
        # print(result)
        if _result.get("code") == 200:
            return {
                "original": _result.get("lrc", {}).get("lyric", ""),
                "translation": _result.get("tlyric", {}).get("lyric", ""),
                "romalization": _result.get("romalization", {}).get("lyric", ""),
                "provider": "网易云音乐"
            }
        return None


# 增强版歌词搜索服务
class EnhancedLyricsSearchService:
    def __init__(self):
        self.qq_searcher = QQMusicLyricsSearcher()
        self.netease_searcher = NetEaseMusicLyricsSearcher()

        self.api_endpoints = {
            LyricsSearchProvider.QQ: "https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg",
            LyricsSearchProvider.Kugou: "https://lyrics.kugou.com/search",
            LyricsSearchProvider.Netease: "https://music.163.com/api/song/lyric",

        }

        self.qq_headers = {
            "Referer": "https://y.qq.com/",
            "User-Agent": _user_Agent
        }

        self.kugou_headers = {
            "User-Agent": _user_Agent
        }

    def search_smartly(self, song_info: Dict) -> List[LyricsSearchResult]:
        """智能搜索歌词，优先选择有时间戳、有翻译、匹配度高的"""
        results = []
        # print(song_info)
        # 在线API搜索
        if not results or max((r.match_percentage for r in results if r.match_percentage > 0), default=0) < 90:
            online_results = self._search_online_enhanced(song_info)
            results.extend(online_results)
        # print(results)
        # 3. 计算综合评分并排序
        for _result in results:
            _result.score = self._calculate_comprehensive_score(_result)

        return sorted(results, key=lambda x: x.score, reverse=True)

    def _search_online_enhanced(self, song_info: Dict) -> List[LyricsSearchResult]:
        """增强版在线搜索，整合QQ音乐和网易云音乐"""
        results = []
        query = f"{song_info['artist']} {song_info['title']}"
        # print("QQ音乐搜索")
        # 1. QQ音乐搜索（使用test2.py的类）
        try:
            qq_data = self.qq_searcher.get_lyrics(song_info["title"], song_info["artist"])
            # print("qq_data", qq_data)
            if qq_data and qq_data["original"]:
                _result = LyricsSearchResult()
                _result.provider = LyricsSearchProvider.QQ
                _result.raw = qq_data["original"]
                _result.translation = qq_data.get("translation", "")
                _result.title = song_info["title"]
                _result.artists = song_info["artist"].split(';')
                _result.duration = song_info["duration"]
                _result.has_timestamps = self._has_timestamp(qq_data["original"])
                _result.has_translation = bool(_result.translation)
                _result.match_percentage = MetadataComparer.calculate_score(song_info, _result)
                results.append(_result)
        except Exception as e:
            print(f"QQ音乐搜索失败: {e}")
        # print("网易云音乐搜索")
        # 2. 网易云音乐搜索（使用test2.py的类）
        try:
            netease_data = self.netease_searcher.get_lyrics(song_info["title"], song_info["artist"])
            # print("netease_data", netease_data)
            if netease_data and netease_data["original"]:
                _result = LyricsSearchResult()
                _result.provider = LyricsSearchProvider.Netease
                _result.raw = netease_data["original"]
                _result.translation = netease_data.get("translation", "")
                _result.transliteration = netease_data.get("romalization", "")
                _result.title = song_info["title"]
                _result.artists = song_info["artist"].split(';')
                _result.duration = song_info["duration"]
                _result.has_timestamps = self._has_timestamp(netease_data["original"])
                _result.has_translation = bool(_result.translation)
                _result.has_romalization = bool(_result.transliteration)
                _result.match_percentage = MetadataComparer.calculate_score(song_info, _result)
                results.append(_result)
        except Exception as e:
            print(f"网易云音乐搜索失败: {e}")

        # 3. 酷狗音乐搜索
        try:
            kugou_results = self._search_kugou_music(query, song_info)
            results.extend(kugou_results)
        except Exception as e:
            print(f"酷狗音乐搜索失败: {e}")

        return results

    def _search_kugou_music(self, query: str, song_info: Dict) -> List[LyricsSearchResult]:
        """搜索酷狗音乐歌词"""
        results = []
        search_params = {
            "keyword": query,
            "page": 1,
            "pagesize": 5,
            "userid": -1,
            "clientver": "",
            "platform": "WebFilter",
            "tag": "Lyric",
            "filter": 2,
            "iscorrection": 1,
            "privilege_filter": 0
        }

        resp = requests.get(self.api_endpoints[LyricsSearchProvider.Kugou],
                            params=search_params,
                            headers=self.kugou_headers)
        search_data = resp.json()

        if search_data.get("status") != 1 or not search_data.get("data", {}).get("lists"):
            return results

        for item in search_data["data"]["lists"]:
            lyric_url = (f"https://lyrics.kugou.com/"
                         f"download?ver=1&client=pc&id="
                         f"{item['id']}&accesskey="
                         f"{item['accesskey']}"
                         f"&fmt=lrc&charset=utf8")
            lyric_resp = requests.get(lyric_url, headers=self.kugou_headers)
            lyric_data = lyric_resp.json()
            print("kugou_data:", lyric_data)
            if lyric_data.get("status") != 1 or not lyric_data.get("content"):
                continue

            # 检查是否有翻译（酷狗歌词通常将翻译放在原文后面）
            content = lyric_data["content"]
            has_translation = False
            translation = ""

            # 简单的翻译检测
            lines = content.split('\n')
            if len(lines) > 0 and any('翻译' in line for line in lines[:5]):
                has_translation = True
                # 提取翻译部分（简化实现）
                trans_start = next((i for i, line in enumerate(lines) if '翻译' in line), -1)
                if trans_start >= 0:
                    translation = '\n'.join(lines[trans_start:])

            _result = LyricsSearchResult()
            _result.provider = LyricsSearchProvider.Kugou
            _result.raw = content
            _result.translation = translation
            _result.title = item["SongName"]
            _result.artists = [item["SingerName"]]
            _result.duration = item.get("Duration", 0)
            _result.has_timestamps = self._has_timestamp(content)
            _result.has_translation = has_translation
            _result.has_romalization = False
            _result.match_percentage = MetadataComparer.calculate_score(song_info, _result)
            results.append(_result)

        return results

    @staticmethod
    def _calculate_comprehensive_score(_result: LyricsSearchResult) -> float:
        """计算综合评分（优先时间戳和翻译）"""
        base_score = _result.match_percentage / 100.0

        # 加分项
        if _result.has_timestamps:
            base_score += 0.2  # 有时间戳加20%

        if _result.has_translation:
            base_score += 0.15  # 有翻译加15%

        # 根据来源调整权重
        provider_weights = {
            LyricsSearchProvider.QQ: 1.0,
            LyricsSearchProvider.Netease: 1.0,
            LyricsSearchProvider.Kugou: 0.9,
        }

        weight = provider_weights.get(_result.provider, 1.0)
        return min(base_score * weight, 1.0) * 100  # 确保不超过100分

    @staticmethod
    def _has_timestamp(content: str) -> bool:
        """检查歌词是否包含时间戳"""
        patterns = [
            r"\[\d+:\d+(\.\d+)?\]",  # LRC格式: [mm:ss.xx]
            r"<\d+:\d+(\.\d+)?>",  # TTML格式
            r"begin=\".+?\"",  # XML格式
            r"\d+:\d+(\.\d+)?\s*[-→]"  # 其他格式
        ]
        return any(re.search(pattern, content) for pattern in patterns)


# 元数据比较器
class MetadataComparer:
    @staticmethod
    def calculate_score(music_meta: Dict, lyric_meta: LyricsSearchResult) -> int:
        """计算元数据匹配度"""
        weight_title = 0.4
        weight_artist = 0.4
        weight_duration = 0.2

        title_score = fuzz.token_sort_ratio(
            music_meta.get("title", "").lower(),
            lyric_meta.title.lower() if lyric_meta.title else ""
        ) / 100

        artist_score = fuzz.token_sort_ratio(
            music_meta.get("artist", "").lower(),
            ";".join(lyric_meta.artists).lower() if lyric_meta.artists else ""
        ) / 100

        duration_score = MetadataComparer._duration_similarity(
            music_meta.get("duration", 0),
            lyric_meta.duration or 0
        )

        total = title_score * weight_title + artist_score * weight_artist + duration_score * weight_duration
        return int(total * 100)

    @staticmethod
    def _duration_similarity(music_dur: float, lyric_dur: float) -> float:
        """计算时长相似度"""
        if music_dur <= 0 or lyric_dur <= 0:
            return 0.0
        diff = abs(music_dur - lyric_dur)
        if diff <= 3:
            return 1.0
        if diff >= 20:
            return 0.0
        return 1.0 - ((diff - 3) / 17)


# 增强版歌词处理器
class EnhancedLyricsProcessor:
    def __init__(self):
        self.search_service = EnhancedLyricsSearchService()

    def read_music_metadata(self, music_path: str) -> Optional[Dict]:
        """读取音乐文件元数据"""
        try:
            audio = mutagen.File(music_path)
            if not audio:
                return None

            metadata = {
                "title": self._get_tag(audio, ["TIT2", "title", "TITLE"]),
                "artist": self._get_tag(audio, ["TPE1", "artist", "ARTIST"]),
                "album": self._get_tag(audio, ["TALB", "album", "ALBUM"]),
                "duration": audio.info.length if hasattr(audio.info, 'length') else 0,
                "path": music_path
            }
            return metadata
        except Exception as e:
            print(traceback.format_exc())
            print(f"读取元数据失败: {e}")
            return None

    @staticmethod
    def _get_tag(audio, tags: List[str]) -> str:
        """提取元数据标签"""
        for tag in tags:
            if tag in audio:
                value = audio[tag]
                return str(value[0]) if isinstance(value, list) else str(value)
        return ""

    @staticmethod
    def embed_lyrics(music_path: str, lyrics_content: str, translation: str = None) -> bool:
        """嵌入歌词到音乐文件（支持原文和翻译）"""
        try:
            # 合并原文和翻译（如果有）
            full_content = lyrics_content
            if translation and translation.strip():
                full_content = f"{lyrics_content}\n\n--- Translation ---\n{translation}"

            if music_path.lower().endswith('.mp3'):
                audio = ID3(music_path) if Path(music_path).exists() else ID3()
                audio["USLT::eng"] = USLT(
                    encoding=3,
                    lang='eng',
                    desc='Embedded Lyrics',
                    text=full_content
                )
                audio.save(music_path)
                return True

            elif music_path.lower().endswith('.flac'):
                audio = FLAC(music_path)
                audio["LYRICS"] = full_content
                audio.save()
                return True

            return False
        except Exception as e:
            print(f"嵌入歌词失败: {e}")
            return False

    def search_best_lyrics(self, music_path: str):
        result_info = {
            "success": False,
            "message": "",
            "provider": "",
            "score": 0,
            "has_translation": False
        }

        # 1. 读取音乐元数据
        music_meta = self.read_music_metadata(music_path)
        if not music_meta:
            result_info["message"] = "无法读取音乐元数据"
            return result_info

        print(f"正在为 {music_meta['title']} - {music_meta['artist']} 搜索歌词...")

        # 2. 搜索歌词
        results = self.search_service.search_smartly(music_meta)
        if not results:
            result_info["message"] = "未找到任何歌词"
            return result_info

        # 3. 显示搜索结果
        print(f"找到 {len(results)} 个结果:")
        for i, _result in enumerate(results[:5]):  # 只显示前5个
            print(f"  {i + 1}. {_result.provider}: {_result.match_percentage}%匹配, "
                  f"综合评分: {_result.score:.1f}, "
                  f"时间戳: {'有' if _result.has_timestamps else '无'}, "
                  f"翻译: {'有' if _result.has_translation else '无'}")

        # 4. 选择最佳匹配
        best_result = results[0]
        print(f"\n最佳匹配: {best_result.provider} "
              f"(匹配度: {best_result.match_percentage}%, "
              f"综合评分: {best_result.score:.1f})")
        # if best_result.score >= min_score and best_result.raw:
        return best_result

    def process_music_file(self, music_path: str, min_score: int = 70) -> Dict:
        """处理单个音乐文件：搜索并嵌入最佳歌词

        Args:
            music_path: 音乐文件路径
            min_score: 最小综合评分阈值（0-100）

        Returns:
            Dict: 处理结果信息
        """
        result_info = {
            "success": False,
            "message": "",
            "provider": "",
            "score": 0,
            "has_translation": False
        }

        # 1. 读取音乐元数据
        music_meta = self.read_music_metadata(music_path)
        if not music_meta:
            result_info["message"] = "无法读取音乐元数据"
            return result_info

        print(f"正在为 {music_meta['title']} - {music_meta['artist']} 搜索歌词...")

        # 2. 搜索歌词
        results = self.search_service.search_smartly(music_meta)
        if not results:
            result_info["message"] = "未找到任何歌词"
            return result_info

        # 3. 显示搜索结果
        print(f"找到 {len(results)} 个结果:")
        for i, _result in enumerate(results[:5]):  # 只显示前5个
            print(f"  {i + 1}. {_result.provider}: {_result.match_percentage}%匹配, "
                  f"综合评分: {_result.score:.1f}, "
                  f"时间戳: {'有' if _result.has_timestamps else '无'}, "
                  f"翻译: {'有' if _result.has_translation else '无'}")

        # 4. 选择最佳匹配
        best_result = results[0]
        print(f"\n最佳匹配: {best_result.provider} "
              f"(匹配度: {best_result.match_percentage}%, "
              f"综合评分: {best_result.score:.1f})")

        # 5. 检查是否符合要求
        if best_result.score >= min_score and best_result.raw:
            # 嵌入歌词
            success = self.embed_lyrics(music_path, best_result.raw, best_result.translation)
            if success:
                result_info["success"] = True
                result_info["message"] = f"歌词嵌入成功（{best_result.provider}）"
                result_info["provider"] = best_result.provider
                result_info["score"] = best_result.score
                result_info["has_translation"] = best_result.has_translation

                if best_result.has_translation:
                    print("✓ 歌词包含翻译")
                if not best_result.has_timestamps:
                    print("⚠ 注意：歌词不包含时间戳")
            else:
                result_info["message"] = "嵌入歌词失败"
        else:
            result_info["message"] = f"未找到足够匹配的歌词（最低要求: {min_score}分）"

        return result_info

    def batch_process(self, directory: str, extensions: List[str] = None, min_score: int = 70):
        """批量处理目录中的音乐文件"""
        if extensions is None:
            extensions = ['.mp3', '.flac', '.m4a', '.wav']

        music_files: list[Path] = []
        for item in Path(directory).iterdir():
            if item.suffix in extensions:
                music_files.append(item)

        print(f"找到 {len(music_files)} 个音乐文件")

        results = {
            "total": len(music_files),
            "success": 0,
            "failed": 0,
            "details": []
        }
        music_files_num = len(music_files)
        for i, _music_file in enumerate(music_files, 1):
            print(f"\n[{i}/{music_files_num}] 处理: {_music_file.name}")
            _result = self.process_music_file(str(_music_file), min_score)
            results["details"].append({
                "file": _music_file,
                "result": _result
            })

            if _result["success"]:
                results["success"] += 1
                print(f"✓ 成功")
            else:
                results["failed"] += 1
                print(f"✗ 失败: {_result['message']}")

        print(f"\n处理完成:")
        print(f"  成功: {results['success']}")
        print(f"  失败: {results['failed']}")

        return results


# 使用示例
if __name__ == "__main__":
    processor = EnhancedLyricsProcessor()

    # 单文件处理示例
    music_file = r"D:\Temp\花の塔 - 酸欠少女さユり.mp3"

    if Path(music_file).exists():
        result = processor.process_music_file(music_file, min_score=70)
        print(f"\n结果: {'成功' if result['success'] else '失败'}")
        print(f"详细信息: {result['message']}")
    else:
        print(f"文件不存在: {music_file}")

        # 使用示例文件（如果存在）
        import glob

        sample_files = glob.glob("*.mp3") + glob.glob("*.flac")
        if sample_files:
            sample_file = sample_files[0]
            print(f"\n使用示例文件: {sample_file}")
            result = processor.process_music_file(sample_file, min_score=70)
            print(f"\n结果: {'成功' if result['success'] else '失败'}")
            print(f"详细信息: {result['message']}")
