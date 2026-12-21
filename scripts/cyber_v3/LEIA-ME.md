# VoidBR • Sudo Cyber V3

Preserve avatar/personagens/Sudo_Cyber.png original (1254 × 1254). A V6 do Core continua independente. Usa Python com NumPy, g++ C++17 e FFmpeg com qtrle.

A partir da pasta do projeto (~/VoidBR-Studio), escolha um modo.

- Referência Robot 03 já salva, processamento local
  `.venv/bin/python scripts/cyber_v3/animar.py`
- Gravação local
  `.venv/bin/python scripts/cyber_v3/animar.py --audio "caminho/voz.wav"`
- Texto enviado ao Edge-TTS pelo scripts/voz.sh do projeto híbrido
  `.venv/bin/python scripts/cyber_v3/animar.py --texto "Dica rápida! Use a tecla Tab para completar o comando."`

Cada execução mostra o caminho de um novo exportados/animacoes/cyber_v3_.../Cyber.mov com transparência, 768 × 768, 24 fps e som mono PCM de 48 kHz. Reserve cerca de 17 MiB por segundo. A animação adiciona 11 quadros antes da fala e 14 depois para as transições. Use --sem-transicao para dispensar essas margens e a entrada e saída. O bico responde à intensidade da fala. As expressões e os gestos são aproximações procedurais.

No Kdenlive, coloque o MOV numa faixa de vídeo acima do terminal. Mantenha o áudio vinculado e use o efeito Transformar para redimensionar e posicionar em um canto livre. Se o arquivo estiver em um player com fundo preto, valide a transparência sobre outra imagem na timeline.
