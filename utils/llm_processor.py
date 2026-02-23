import openai
from typing import List, Generator

def split_text_into_chunks(text: str, max_chars: int = 4000) -> List[str]:
    """
    将长文本切分为较小的块，每块尽量保持段落完整性。
    
    Args:
        text (str): 原始文本内容。
        max_chars (int): 每个分块的最大字符数（约等于 2000-3000 tokens）。
        
    Returns:
        List[str]: 切分后的文本块列表。
    """
    # 首先按双换行符（段落）切分
    paragraphs = text.split('\n\n')
    chunks = []
    current_chunk = []
    current_length = 0
    
    for para in paragraphs:
        # 如果单个段落本身就超长（极少见情况），强行切分
        if len(para) > max_chars:
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_length = 0
            
            # 将超长段落按 max_chars 切分
            for i in range(0, len(para), max_chars):
                chunks.append(para[i:i+max_chars])
            continue

        # 如果加上当前段落会超出限制，则先保存当前块
        if current_length + len(para) > max_chars:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [para]
            current_length = len(para)
        else:
            current_chunk.append(para)
            current_length += len(para)
            
    # 添加最后一个块
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))
        
    return chunks

def process_chunk_with_llm(chunk: str, client: openai.Client, model: str) -> str:
    """
    调用 LLM API 对文本块进行校对和排版。
    
    Args:
        chunk (str): 文本块内容。
        client (openai.Client): OpenAI 客户端实例。
        model (str): 模型名称。
        
    Returns:
        str: 处理后的 Markdown 文本。
    """
    system_prompt = (
        "你是一个专业的图书排版编辑与校对员。\n"
        "任务：\n"
        "1. 修正明显的错别字和标点错误。\n"
        "2. 识别文本中的“卷”、“章”、“节”等标题结构。\n"
        "输出格式要求：\n"
        "- 严格以 Markdown 格式输出。\n"
        "- 如果是第一级标题（如“第X卷”），使用 `# ` 前缀。\n"
        "- 如果是第二级标题（如“第X章”），使用 `## ` 前缀。\n"
        "- 正文保持原样排版，段落间保留空行。\n"
        "- 不要输出任何除了排版后文本之外的解释性废话（如“好的，这是处理后的文本...”）。\n"
        "- 不要使用代码块包裹输出，直接输出 Markdown 文本。"
    )
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": chunk}
            ],
            temperature=0.3, # 较低的温度以保证排版稳定性
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error processing chunk: {str(e)}\n\n{chunk}" # 发生错误时保留原文，避免数据丢失

def process_text_stream(text: str, api_key: str, base_url: str, model: str) -> Generator[str, None, None]:
    """
    生成器函数，处理整个文本并逐步返回结果。
    
    Args:
        text (str): 完整文本。
        api_key (str): API Key。
        base_url (str): API Base URL。
        model (str): 模型名称。
        
    Yields:
        str: 处理完的一个文本块。
    """
    client = openai.Client(api_key=api_key, base_url=base_url)
    chunks = split_text_into_chunks(text)
    
    for i, chunk in enumerate(chunks):
        processed_chunk = process_chunk_with_llm(chunk, client, model)
        yield processed_chunk
