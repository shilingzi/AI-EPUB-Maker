# AI-EPUB-Maker

这是一个基于 Python 和 AI 的 Web 工具，可以将纯文本 (TXT) 文件自动校对并排版为高质量的 EPUB 电子书。

## 功能特点

*   **智能分块**：自动将长文本切分为适合 LLM 处理的小块。
*   **AI 校对与排版**：利用大模型修正错别字，并识别“卷”、“章”等标题结构。
*   **完美目录**：根据识别到的标题自动生成嵌套的 EPUB 目录 (TOC)。
*   **简洁界面**：基于 Streamlit 构建的极简 Web UI。

## 安装与运行

1.  **安装依赖**：

    ```bash
    pip install -r requirements.txt
    ```

2.  **运行应用**：

    ```bash
    streamlit run app.py
    ```

3.  **使用说明**：
    *   在侧边栏输入您的 OpenAI API Key (支持自定义 Base URL)。
    *   上传 TXT 文件。
    *   点击“开始处理”按钮。
    *   等待处理完成后下载生成的 EPUB 文件。

## 注意事项

*   请确保上传的 TXT 文件为 UTF-8 或 GBK 编码。
*   处理速度取决于您的网络和 API 响应速度。
*   生成的 EPUB 文件默认保存在项目根目录下，下载后可直接阅读。
