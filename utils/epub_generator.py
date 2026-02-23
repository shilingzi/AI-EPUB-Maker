import os
import re
import markdown
from ebooklib import epub
from typing import List, Dict, Any, Tuple

def parse_markdown_structure(text: str) -> List[Dict[str, Any]]:
    """
    解析 Markdown 文本，提取标题结构和正文。
    
    返回结构示例:
    [
        {"level": 1, "title": "第一卷", "content": "...", "children": []},
        {"level": 2, "title": "第一章", "content": "...", "children": []}, # 扁平化列表更易处理，或者直接生成对象
    ]
    这里我们采用扁平化列表，包含 level 信息，方便后续构建 TOC。
    """
    lines = text.split('\n')
    sections = []
    
    # 初始化一个默认部分，用于存放开头可能没有标题的内容（如前言）
    current_section = {
        "level": 0,
        "title": "前言/开始",
        "content_lines": []
    }
    
    for line in lines:
        stripped_line = line.strip()
        
        # 识别一级标题 (# )
        if stripped_line.startswith('# '):
            # 保存之前的章节
            if current_section["content_lines"] or current_section["level"] > 0:
                current_section["content"] = "\n".join(current_section["content_lines"])
                del current_section["content_lines"]
                sections.append(current_section)
            
            # 开启新的一级章节
            current_section = {
                "level": 1,
                "title": stripped_line[2:].strip(), # 去掉 '# '
                "content_lines": []
            }
            
        # 识别二级标题 (## )
        elif stripped_line.startswith('## '):
            # 保存之前的章节
            if current_section["content_lines"] or current_section["level"] > 0:
                current_section["content"] = "\n".join(current_section["content_lines"])
                del current_section["content_lines"]
                sections.append(current_section)
                
            # 开启新的二级章节
            current_section = {
                "level": 2,
                "title": stripped_line[3:].strip(), # 去掉 '## '
                "content_lines": []
            }
            
        else:
            current_section["content_lines"].append(line)
            
    # 添加最后一个章节
    if current_section["content_lines"] or current_section["level"] > 0:
        current_section["content"] = "\n".join(current_section["content_lines"])
        del current_section["content_lines"]
        sections.append(current_section)
        
    return sections

def create_epub_from_markdown(title: str, author: str, markdown_content: str, output_filename: str) -> str:
    """
    将 Markdown 内容转换为 EPUB 文件。
    
    Args:
        title (str): 书籍标题。
        author (str): 作者。
        markdown_content (str): 完整的 Markdown 文本。
        output_filename (str): 输出文件名（包含路径）。
        
    Returns:
        str: 生成文件的路径。
    """
    book = epub.EpubBook()
    
    # 设置元数据
    book.set_identifier(f'id_{hash(title)}')
    book.set_title(title)
    book.set_language('zh')
    book.add_author(author)
    
    # 解析结构
    sections = parse_markdown_structure(markdown_content)
    
    spine = ['nav'] # 阅读顺序
    toc = []        # 目录结构
    
    # 用于构建嵌套目录的辅助变量
    # current_vol_node 结构: (epub.Section('卷名'), [章节列表])
    current_vol_node = None 
    current_vol_chapters = []
    
    chapters_objs = []
    
    for i, section in enumerate(sections):
        # 忽略空的前言（如果没有内容）
        if section['level'] == 0 and not section['content'].strip():
            continue
            
        # 将 Markdown 正文转换为 HTML
        # 使用 markdown 库，并启用扩展以更好支持中文排版
        html_content = markdown.markdown(section['content'])
        
        # 创建章节文件名
        file_name = f'chapter_{i}.xhtml'
        chapter = epub.EpubHtml(title=section['title'], file_name=file_name, lang='zh')
        
        # 构建 HTML 内容，添加标题和正文
        # CSS 样式可以稍微美化一下
        chapter.content = f'<h1>{section["title"]}</h1>{html_content}'
        
        # 添加到书籍
        book.add_item(chapter)
        chapters_objs.append(chapter)
        spine.append(chapter)
        
        # 构建 TOC 逻辑
        if section['level'] == 1:
            # 如果之前有一个正在构建的卷，先把它加入 TOC
            if current_vol_node:
                toc.append((current_vol_node, current_vol_chapters))
                current_vol_chapters = []
                current_vol_node = None
            
            # 设置当前卷节点，但不直接加入 TOC（等待子章节）
            # 注意：如果一级标题本身也有内容，它也可以作为一个 Link，但在 ebooklib 中 Section 通常作为容器
            # 这里我们把一级标题既作为 Section 容器，也作为一个可点击的 Link（如果它有内容的话）
            # 为了简化逻辑，我们假设一级标题主要是容器。如果它有内容，内容在上面已经生成了 chapter 对象
            
            current_vol_node = epub.Section(section['title'], href=file_name)
            # 同时也把这个一级标题本身作为一个条目加入到 spine (上面已经加了)
            
        elif section['level'] == 2:
            if current_vol_node:
                # 如果在卷下面，加入当前卷的章节列表
                current_vol_chapters.append(chapter)
            else:
                # 如果没有卷（直接是章），直接加入 TOC 顶层
                toc.append(chapter)
        else:
            # level 0 (前言等)
            toc.append(chapter)
            
    # 循环结束后，检查是否还有未添加的卷
    if current_vol_node:
        toc.append((current_vol_node, current_vol_chapters))
        
    # 设置目录
    book.toc = toc
    
    # 添加必要的导航文件
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    # 设置 CSS
    style = 'body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; line-height: 1.6; } h1 { text-align: center; } p { margin-bottom: 1em; text-indent: 2em; }'
    nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style)
    book.add_item(nav_css)
    
    # 设置阅读顺序
    book.spine = spine
    
    # 生成文件
    epub.write_epub(output_filename, book, {})
    
    return output_filename
