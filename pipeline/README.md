# Pipeline OVER7 — 2 vídeos/dia no Instagram @over7oficial

Cada execução: cria 1 vídeo NOVO, salva em `videos/`, faz push e posta via Windsor.

## Regras de conteúdo
- **NARRAÇÃO SEMPRE (pedido do João, 30/11/2026):** todo vídeo sai narrado (voz Roberta do vidIQ). Fluxo: 1) vidiq_voiceover_generate com scriptLines (uma fala por cena) → pegar startSeconds de cada fala; 2) montar a timeline do script com esses tempos (V = [...], como em exemplos/pipa.py) e deixar a música sintetizada ~-21 dBFS; 3) render + push; 4) vidiq_compose com a cena = URL raw do GitHub (keepNativeAudio true, mantém música/efeitos), voiceover = mcpJobId da narração, captions style none; 5) postar o videoUrl do compose (assets.vidiq.com) com a capa raw do GitHub. As frases na tela devem bater com a narração (mesma pessoa/tempo verbal).
- Conferir nas prévias objetos presos a outros (rabiola saindo da ponta da pipa, linha na mão etc.).
- **SEM VENDA (pedido do João, 30/11/2026):** por enquanto os vídeos são SÓ historinhas. Nada de produto, preço (OVER7 Motion R$27), "link na bio" ou cartão de oferta no vídeo nem na legenda. O fechamento é a moral da história + "Segue pra mais" + logo.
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

## PADRÃO NOVO (a partir de 30/11/2026) — historinhas com bonequinhos "versão premium"
O João achou as historinhas antigas "quadradas/estranhas". Continuam sendo HISTORINHAS COM BONEQUINHOS (personagens, cenário, roteiro com começo-meio-fim), mas com o acabamento do vídeo de venda `exemplos/venda_motion_v2.py`:
- Bonecos mais expressivos e fluidos: corpo com espessura e contorno suave, cabeça com olhos/expressão, poses com easing (nada robótico), sombra no chão, supersampling (desenhar 2x e reduzir).
- Câmera viva: push-in lento, zoom-punch + leve tremida nos momentos de impacto, parallax entre fundo/meio/frente, transições com flash curto ou wipe.
- Cenários com profundidade: gradiente + vinheta + granulado leve, partículas/poeira, glow, luz de recorte; cores escolhidas por cena (paleta diferente a cada vídeo).
- Elementos 3D quando fizer sentido (cartões/objetos com perspectiva via rot3d do exemplo), anéis/partículas nos clímax.
- Tipografia Montserrat Black / Anton, texto branco ou cor clara com contorno escuro — NUNCA texto escuro sobre fundo escuro.
- ENQUADRAMENTO (CRÍTICO): nada importante nos 300px de cima nem nos 450px de baixo (1080x1920); margens laterais 90px. Legendas/frases no terço central.
- NUNCA a mesma frase duas vezes na tela ao mesmo tempo.
- Ritmo de Reels: mudança visual a cada 1-3s, gancho forte no frame 0.
- Áudio: se o vidIQ tiver >= 45 créditos (vidiq_balance), gerar narração em pt-BR com vidiq_voiceover_generate (voz Roberta RGymW84CSmfVugnA5tvA, scriptLines para pegar o tempo de cada fala, tom espontâneo, tags [excited]/[laughs] com moderação) e juntar com vidiq_compose (vídeo do GitHub + voiceover + música, captions style none). Senão, sem narração: música suave sintetizada (como antes) + frases na tela.
- Vídeo enviado ao GitHub deve ter < 90 MB (reencodar com crf 23 + hqdn3d se precisar).
- Final: "Segue pra mais" → logo OVER7 (pipeline/OVER7_foto_perfil.png) + @over7oficial.
