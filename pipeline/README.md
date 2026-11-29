# Pipeline OVER7 — 2 vídeos/dia no Instagram @over7oficial

Cada execução: cria 1 vídeo NOVO, salva em `videos/`, faz push e posta via Windsor.

## Regras de conteúdo
- Historinhas com bonequinhos (estilo dos `exemplos/`), 9:16 1080x1920, 30fps, ~25–35s.
- CENÁRIO E ROTEIRO NOVOS a cada vídeo. Nunca repetir cenários já usados (ver `usados.md`).
  Proibido: computador, cavando, escada/elevador, janela na chuva, skate, boxe, voyage/VHS.
- Hook forte já no 1º frame (texto grande). Tema: empreender, renda extra, disciplina, começar.
- Termina com "Segue pra mais" antes do logo OVER7.
- TODOS os vídeos diferentes entre si: cenário, personagens, paleta de cores, roteiro, frase e enquadramento. Nunca reaproveitar a mesma estrutura de cena seguida.
- Áudio: MÚSICA DE FUNDO suave sintetizada com numpy (progressão de acordes + melodia simples tipo lo-fi/piano/pad, andamento calmo), volume baixo (pico ~ -18 dBFS), fade in/out, + efeitos sonoros discretos. Nada estrondoso, SEM batida constante ("tuque"), sem música com direitos.
- Alternar formatos às vezes: tela dividida (isso vs aquilo), quiz A/B/C.

## Postagem
- URL: https://raw.githubusercontent.com/over7-videos/over7-videos/main/videos/<arquivo>.mp4
- Windsor: connector `instagram`, account `17841471165157629`, action `create_video_post`,
  com caption (hook + 2–3 linhas + CTA "Siga @over7oficial e comece hoje 🚀" + 5 hashtags),
  share_to_feed true e CAPA caprichada via cover_url: gerar `videos/<arquivo>_capa.jpg` (1080x1920 JPEG)
  com o frame mais bonito do vídeo + título grande e curto (3-5 palavras) legível no centro (zona segura do grid 1080x1350),
  com contraste forte. Enviar junto no mesmo push. Não usar thumb_offset quando houver cover_url.
- Se algo der errado (render, push, post), tentar corrigir; se não der, terminar com mensagem clara "⚠️ PROBLEMA:" explicando o que houve.
- Depois de postar, adicionar linha em `usados.md` (data, arquivo, cenário, media id).
