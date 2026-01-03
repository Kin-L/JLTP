document.addEventListener('DOMContentLoaded', function() {
    // 元素获取
    const uploadBox = document.getElementById('uploadBox');
    const fileInput = document.getElementById('fileInput');
    const uploadBtn = document.getElementById('uploadBtn');
    const fileInfo = document.getElementById('fileInfo');
    const statusBar = document.getElementById('statusBar');
    const japaneseText = document.getElementById('japaneseText');
    const translationText = document.getElementById('translationText');
    const phoneticText = document.getElementById('phoneticText');
    const editText = document.getElementById('editText');
    const embedBtn = document.getElementById('embedBtn');
    const downloadBtn = document.getElementById('downloadBtn');
    const copyBtn = document.getElementById('copyBtn');
    const pasteBtn = document.getElementById('pasteBtn');
    const seq1 = document.getElementById("seq1")
    const seq2 = document.getElementById("seq2")
    const seq3 = document.getElementById("seq3")
    const seq4 = document.getElementById("seq4")
    const ai_select = document.getElementById("ai_select")
    const api_key = document.getElementById("api_key")
    const copyPBtn = document.getElementById('copyPBtn');
    const copyTBtn = document.getElementById('copyTBtn');
    const copyPTBtn = document.getElementById('copyPTBtn');
    const copyPtext = "日语歌词注音助手：\n1. 全量处理输入行，按编号顺序输出\n2. 输出格式：`编号||平假名`\n3. 注音规则：仅标日语汉字，平/片假名、英文保留原样，准确体现长音/促音\n4. 专有名词优先公认音译，无则自译\n5. 纯输出内容，无额外信息，每行以换行符结束"
    const copyTtext = "日语歌词翻译助手：\n全量按编号顺序处理，输出`编号||中文翻译`。\n翻译优先传情达意，次文化适配，最后保准确。\n专有名词优先公认音译，无则自译并标注属性；\n拟声/语气/外来语保留原文，中文择最贴表达；\n模糊双关选合情感意境解；标点原文保留，中文用对应标点。\n纯输出无额外信息，每行以换行符结束。"
    const copyPTtext = "日语歌词译注助手：\n全量按编号顺序处理，输出`编号||平假名||中文翻译`。\n翻译优先传情达意，次文化适配，最后保准确。\n注音仅标日语汉字，平/片假名、英文保留，长音/促音准确。\n专有名词优先公认音译，无则自译并标注属性；\n拟声/语气/外来语保留原文，中文择最贴表达；\n模糊双关选合情感意境解；标点原文保留，中文用对应标点。\n纯输出无额外信息，每行以换行符结束。"
    let currentFilename = '';
    
    // 拖放功能
    uploadBox.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadBox.style.borderColor = '#4285f4';
        uploadBox.style.backgroundColor = '#f8f9fa';
    });
    
    uploadBox.addEventListener('dragleave', function() {
        uploadBox.style.borderColor = '#ccc';
        uploadBox.style.backgroundColor = 'white';
    });
    
    uploadBox.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadBox.style.borderColor = '#ccc';
        uploadBox.style.backgroundColor = 'white';
        
        if (e.dataTransfer.files.length > 0) {
            fileInput.files = e.dataTransfer.files;
            uploadFile();
        }
    });
    
    // 点击上传按钮
    uploadBtn.addEventListener('click', function(e){
            fileInput.click();
        });
    fileInput.addEventListener('change', uploadFile);
    
    // 嵌入歌词按钮
    embedBtn.addEventListener('click', embedLyrics);
    
    // 下载按钮
    downloadBtn.addEventListener('click', function(e) {
        if (currentFilename) {
            window.location.href = `/download/${encodeURIComponent(currentFilename)}`;
        };
    });

    // 复制按钮
    copyBtn.addEventListener('click', function(e) {
     try {

        const text = editText.value;
        navigator.clipboard.writeText(text);}
        catch(error){
        statusBar.textContent = '复制失败:' +  error;
        }});

    async function pasteFromClipboard() {
            try {
                // 等待 readText() 执行完成，获取真正的文本
                const text = await navigator.clipboard.readText();
                return text;
            } catch (err) {
                statusBar.textContent = '粘贴失败:' +  err;
                return '';
            }
        }
    // 粘贴按钮
    pasteBtn.addEventListener('click', async () =>  {
     try {
    const text = await pasteFromClipboard();
    if (text) {
             editText.value = text;
    statusBar.textContent = "粘贴成功";
        }
   else{statusBar.textContent = '粘贴失败:' +  err;}
    }catch (err) {
            statusBar.textContent = '粘贴失败:' +  err;
        }});
    copyPBtn.addEventListener('click', function(e) {
     try {
        navigator.clipboard.writeText(copyPtext);
        statusBar.textContent = '已复制提示词到粘贴板';
        }
        catch(error){
        statusBar.textContent = '复制提示词失败:' +  error;
        }});
copyTBtn.addEventListener('click', function(e) {
     try {
        navigator.clipboard.writeText(copyTtext);
        statusBar.textContent = '已复制提示词到粘贴板';}
        catch(error){
        statusBar.textContent = '复制提示词失败:' +  error;
        }});
copyPTBtn.addEventListener('click', function(e) {
     try {
        navigator.clipboard.writeText(copyPTtext);
        statusBar.textContent = '已复制提示词到粘贴板';}
        catch(error){
        statusBar.textContent = '复制提示词失败:' +  error;
        }});
    // 上传文件函数
    function uploadFile() {
        const file = fileInput.files[0];
        if (!file) {
            alert('请选择音频文件');
            return;
        }
        
        // 检查文件格式
        const supportedFormats = ['.mp3', '.opus', '.ogg', '.flac', '.wav', '.m4a'];
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        if (!supportedFormats.includes(ext)) {
            alert(`不支持的文件格式，支持格式：${supportedFormats.join(', ')}`);
            return;
        }
        
        // 创建FormData
        const formData = new FormData();
        formData.append('file', file);
        // 发送上传请求
        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                fileInfo.textContent = `当前文件：${data.filename}`;
                currentFilename = data.filename;
                statusBar.textContent = data.message;
                
                // 开始轮询状态
                pollStatus();
            } else {
                alert(data.message);
                statusBar.textContent = `错误：${data.message}`;
            }
        })
        .catch(error => {
            console.error('上传失败:', error);
            statusBar.textContent = '上传失败：网络错误';
        });
    }
    
    // 轮询状态
    function pollStatus() {
        const poll = setInterval(() => {
            fetch('/status')
            .then(response => response.json())
            .then(data => {
                // 更新状态
                statusBar.textContent = data.status;
                
                // 更新文件名
                if (data.filename) {
                    fileInfo.textContent = `当前文件：${data.filename}`;
                    currentFilename = data.filename;
                }
                
                // 更新歌词内容
                if (data.japanese_text) {
                    japaneseText.value = data.japanese_text;
                }
                if (data.translation_text) {
                    translationText.value = data.translation_text;
                }
                if (data.phonetic_text) {
                    phoneticText.value = data.phonetic_text;
                }
                if (data.edit_text) {
                    editText.value = data.edit_text;
                }
                if (data.status.includes('歌词匹配完成')
                && (ai_select.value != "disable" )
                && api_key) {
                embedBtn.click();
                    statusBar.textContent = "开始自动AI翻译/注音,等待反馈..."
                }
                // 如果处理完成，停止轮询
                if (data.status.includes('完成') || data.status.includes('失败') || data.status.includes('未找到')) {
                    clearInterval(poll);
                }
            })
            .catch(error => {
                console.error('获取状态失败:', error);
                clearInterval(poll);
            });
        }, 1000);
    }
    
    // 嵌入歌词
    function embedLyrics() {
        const japaneseContent = japaneseText.value;
        const translationContent = translationText.value;
        const phoneticContent = phoneticText.value;
        const editContent = editText.value;
        const seq1Content = seq1.value;
        const seq2Content = seq2.value;
        const seq3Content = seq3.value;
        const seq4Content = seq4.value;
        const aiSelectContent = ai_select.value;
        const apiKeyContent = api_key.value;

        fetch('/embed', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                edit_content: editContent,
                japanese_content: japaneseContent,
                translation_content: translationContent,
                phonetic_content: phoneticContent,
                seq1_content: seq1Content,
                seq2_content: seq2Content,
                seq3_content: seq3Content,
                seq4_content: seq4Content,
                ai_Select_content: aiSelectContent,
                api_key_content: apiKeyContent
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                alert(data.message);
                statusBar.textContent = data.message;
            } else {
                alert(data.message);
                statusBar.textContent = `错误：${data.message}`;
            }
        })
        .catch(error => {
            console.error('嵌入歌词失败:', error);
            statusBar.textContent = '嵌入歌词失败：网络错误';
        });
    }
});