# VooSync

Sincronize em lote os vídeos da câmera de ação com o DVR dos óculos ou a stickcam e gere timelines editáveis para o DaVinci Resolve. A análise é local. O programa mantém os vídeos originais e grava apenas os projetos FCPXML e um resumo.

**Inspiração e créditos** — O [FPV Sync, criado por platy4](https://github.com/platy4/fpv-sync), inspirou a ideia de identificar e sincronizar automaticamente voos de FPV. O projeto original integra-se ao Premiere Pro. O VooSync é uma implementação independente para DaVinci Resolve, sem vínculo oficial com o autor original.

## Como usar no Windows

1. Extraia o ZIP e abra VooSync.exe. Mantenha a pasta `_internal` ao lado do executável. Se estiver usando o código-fonte, siga as instruções de desenvolvimento abaixo.
2. Selecione os vídeos da câmera do drone e os da segunda câmera. É possível selecionar arquivos avulsos ou uma pasta por câmera. O programa lê apenas o primeiro nível da pasta.
3. Marque **DVR** para comparar cenas ou **Stickcam** para comparar áudio. Escolha o layout, o formato e a pasta de saída. Clique em **Criar projetos**.
4. No Resolve, use **File → Import → Timeline** e selecione o FCPXML da sessão ou de um voo. Mantenha ativadas a importação da mídia e das informações de tamanho. Se o editor pedir a resolução, use a do projeto escolhido.

## Layouts

| Opção | Resultado |
| --- | --- |
| PiP (padrão) | A câmera principal preenche a tela com corte central. A segunda aparece no canto inferior direito. |
| Empilhado (stack) | Action em cima, DVR ou stickcam embaixo. |
| Lado a lado | Action à esquerda e segunda câmera à direita. |
| Só sincronizar | Duas faixas alinhadas sem ajustes de posição ou escala. Oculte a faixa superior para ver a inferior. |
| Todos | Quatro timelines por sessão e por voo no formato escolhido, com uma única análise. |

Formatos a 60 fps: **1:1** (1080×1080, padrão), **9:16** (1080×1920), **4:5** (1080×1350), **16:9** (1920×1080) e **4:3** (1440×1080). O empilhamento e o lado a lado preservam o enquadramento e podem deixar barras. O áudio da segunda câmera fica atenuado.

## Limites da versão experimental

- Escolha uma segunda câmera por execução. O DVR precisa de pelo menos 45 segundos de cenas semelhantes. A stickcam precisa de áudio comum nas duas câmeras por pelo menos 10 segundos. Ruído ou deriva dos relógios podem afetar o resultado por áudio.
- Os arquivos LRF da DJI aceleram a comparação visual. Deixe-os ao lado dos MP4. A união automática de capítulos considera arquivos DJI numerados com horários contíguos.
- Confira o início e o fim de cada voo. A posição, a escala e a velocidade ainda precisam de validação dentro do Resolve. Consulte Resumo.txt para ver os arquivos sem par.
- Não mova os originais. Os projetos contêm caminhos locais e não devem ser publicados com o código.

## Desenvolvimento

Use Python 3.14 x64 com Tk no Windows em um ambiente virtual.

```powershell
python -m pip install -r requirements.txt
python -m unittest -b
python app.py
python -m PyInstaller --windowed --onedir --collect-all av --name VooSync app.py
```

A compilação gera `dist/VooSync`. O aplicativo usa NumPy e PyAV. O PyAV inclui bibliotecas dinâmicas FFmpeg. Consulte as licenças das dependências antes de redistribuir binários.
