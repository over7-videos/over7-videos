# Pipeline OVER7 — 2 vídeos/dia no Instagram @over7oficial

Cada execução: cria 1 vídeo NOVO, salva em `videos/`, faz push e posta via Windsor.

## Regras de conteúdo
- Historinhas com bonequinhos (estilo dos `exemplos/`), 9:16 1080x1920, 30fps, ~25–35s.
- CENÁRIO E ROTEIRO NOVOS a cada vídeo. Nunca repetir cenários já usados (ver `usados.md`).
  Proibido: computador, cavando, escada/elevador, janela na chuva, skate, boxe, voyage/VHS.
- Hook forte já no 1º frame (texto grande). Tema: empreender, renda extra, disciplina, começar.
- Termina com "Segue pra mais" antes do logo OVER7.
- Áudio: pads/efeitos suaves sintetizados, SEM batida constante ("tuque"), sem música com direitos.
- Alternar formatos às vezes: tela dividida (isso vs aquilo), quiz A/B/C.

## Postagem
- URL: https://raw.githubusercontent.com/over7-videos/over7-videos/main/videos/<arquivo>.mp4
- Windsor: connector `instagram`, account `17841471165157629`, action `create_video_post`,
  com caption (hook + 2–3 linhas + CTA "Siga @over7oficial e comece hoje 🚀" + 5 hashtags),
  thumb_offset (ms) no momento visualmente mais forte, share_to_feed true.
- Depois de postar, adicionar linha em `usados.md` (data, arquivo, cenário, media id).
