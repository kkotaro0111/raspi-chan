"""Map the mood of generated text to a face."""
def expression(text):
    if any(word in text for word in ('度', 'ふしぎ', '不思議', 'おや', 'びっくり', '発見', '！')):
        return 2
    if any(word in text for word in ('好き', 'うれし', '楽しい', 'いいな', 'ふわふわ', 'にっこり', 'はちみつ', '幸せ')):
        return 1
    return 0
