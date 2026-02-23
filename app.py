import streamlit as st
import os
import time
from utils.llm_processor import process_text_stream
from utils.epub_generator import create_epub_from_markdown

# 设置页面配置
st.set_page_config(
    page_title="AI-EPUB-Maker",
    page_icon="📚",
    layout="centered"
)

def main():
    st.title("📚 AI-EPUB-Maker")
    st.markdown("上传 TXT 文件，利用 AI 自动校对并生成完美排版的 EPUB 电子书。")

    # --- 侧边栏配置 ---
    with st.sidebar:
        st.header("⚙️ 配置")
        api_key = st.text_input("API Key", type="password", help="请输入您的 OpenAI 格式 API Key")
        base_url = st.text_input("API Base URL", value="https://api.deepseek.com", help="如果您使用中转服务，请修改此地址")
        model_name = st.text_input("Model Name", value="deepseek-chat", help="建议使用 deepseek-chat")
        
        st.markdown("---")
        st.markdown("### 关于")
        st.markdown("本工具将自动识别文本中的“卷”、“章”结构，并生成带目录的 EPUB 文件。")

    # --- 主界面 ---
    
    # 文件上传
    uploaded_file = st.file_uploader("上传 TXT 文件", type=["txt"])
    
    if uploaded_file:
        # 读取文件内容
        try:
            # 尝试 utf-8 解码
            string_data = uploaded_file.getvalue().decode("utf-8")
        except UnicodeDecodeError:
            try:
                # 尝试 gbk 解码 (常见中文编码)
                string_data = uploaded_file.getvalue().decode("gbk")
            except Exception as e:
                st.error(f"文件解码失败，请确保文件为 UTF-8 或 GBK 编码: {e}")
                return

        st.info(f"成功加载文件，字符数: {len(string_data)}")
        
        # 书籍元数据输入
        col1, col2 = st.columns(2)
        with col1:
            book_title = st.text_input("书籍标题", value=os.path.splitext(uploaded_file.name)[0])
        with col2:
            book_author = st.text_input("作者", value="Unknown")

        # 开始处理按钮
        if st.button("🚀 开始 AI 处理与生成", type="primary"):
            if not api_key:
                st.error("请先在侧边栏配置 API Key")
                return
            
            # 初始化/重置 Session State
            st.session_state.processed_markdown = ""
            st.session_state.epub_path = ""
            
            # 进度显示
            progress_bar = st.progress(0)
            status_text = st.empty()
            markdown_preview = st.empty()
            
            full_markdown = []
            
            # 调用流式处理
            try:
                # 估算块数用于进度条
                total_chars = len(string_data)
                # 粗略估计 chunk 数量，假设每个 chunk 4000 字符
                estimated_chunks = (total_chars // 4000) + 1
                
                start_time = time.time()
                
                processed_count = 0
                for chunk_result in process_text_stream(string_data, api_key, base_url, model_name):
                    processed_count += 1
                    full_markdown.append(chunk_result)
                    
                    # 更新进度
                    progress_value = min(processed_count / estimated_chunks, 0.95) # 预留 5% 给最后生成
                    progress_bar.progress(progress_value)
                    status_text.text(f"正在处理第 {processed_count} 个文本块...")
                    
                    # 实时预览最后一块的处理结果
                    with markdown_preview.container():
                        st.markdown("### 实时处理预览 (最新块)")
                        st.markdown(chunk_result[:500] + "..." if len(chunk_result) > 500 else chunk_result)
                
                # 合并结果
                final_markdown = "\n\n".join(full_markdown)
                st.session_state.processed_markdown = final_markdown
                
                # 生成 EPUB
                status_text.text("正在生成 EPUB 文件...")
                output_filename = f"{book_title}.epub"
                # 清理文件名中的非法字符
                output_filename = "".join([c for c in output_filename if c.isalnum() or c in (' ', '.', '_', '-')]).strip()
                
                epub_path = create_epub_from_markdown(book_title, book_author, final_markdown, output_filename)
                st.session_state.epub_path = epub_path
                
                progress_bar.progress(1.0)
                status_text.success(f"处理完成！耗时: {time.time() - start_time:.2f} 秒")
                
            except Exception as e:
                st.error(f"处理过程中发生错误: {str(e)}")
                # 打印堆栈以便调试
                import traceback
                st.code(traceback.format_exc())

    # --- 结果展示与下载 ---
    if "epub_path" in st.session_state and st.session_state.epub_path:
        st.success("🎉 EPUB 电子书生成成功！")
        
        # 读取文件二进制数据
        with open(st.session_state.epub_path, "rb") as f:
            epub_data = f.read()
            
        st.download_button(
            label="⬇️ 下载 EPUB 文件",
            data=epub_data,
            file_name=os.path.basename(st.session_state.epub_path),
            mime="application/epub+zip"
        )
        
        with st.expander("查看完整 Markdown 内容"):
            st.text_area("Markdown", st.session_state.processed_markdown, height=300)

if __name__ == "__main__":
    main()
