from openai import OpenAI
from datetime import datetime


class AIChat:
    def __init__(self, ai_Select, api_key=""):
        self.api_key = api_key
        self.ai_Select = ai_Select
        self.client = None
        if self.ai_Select == "deepseek":
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://api.deepseek.com",
            )
            self.call = self.call_deepseek

    def call(self, *args, **kwargs):
        raise NotImplementedError("未选择有效AI")

    def call_deepseek(self, _user_prompt, _system_prompt, mark=""):
        """
        调用Deepseek
        _user_prompt: str  "role": "user"
        _system_prompt: str "role": "system"
        mark: str output文件备注
        return: dict
        output["reply"]: str 反馈信息
        output["outpath"]: str output文件路径
        """
        messages = [{"role": "system", "content": _system_prompt},
                    {"role": "user", "content": _user_prompt}]

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=messages
        )
        output = response.model_dump()
        output["input"] = _user_prompt
        outpath = "reply/deepseek/" + datetime.now().strftime("%Y-%m-%d %H-%M-%S") + f"{mark}.txt"
        output["outpath"] = outpath
        output["reply"] = response.choices[0].message.content
        with open(outpath, 'a+', encoding='utf-8') as file:
            file.write(str(output))
        return output
