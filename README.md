# Giro 67 — Renderizador automático de Reels

Renderizador exclusivo para o portal https://giro67.com.br, compatível com AutoNews Reels — Giro 67 1.0.0. Gera MP4 vertical 1080 × 1920 e devolve ao WordPress. Não publica diretamente na Meta.

## Configuração

1. Em Settings → Secrets and variables → Actions, cadastre `ANR_SITE_URL` com `https://giro67.com.br` e `ANR_SHARED_SECRET` com o segredo compartilhado mostrado no painel AutoNews Reels, seção 2B.
2. No WordPress, selecione GitHub Actions (externo), informe `Valensuelos/giro67-reels-render` e salve um token fine-grained restrito a este repositório com Actions: Read and write. Desative narração por IA neste modo.
3. Mantenha a preparação e publicação automáticas desligadas durante a homologação. Teste a conexão GitHub no plugin.
4. Em Actions, execute Renderizar Reels com `job_id=0` para executar os testes sem chamar WordPress. Em seguida processe um Reels de teste pelo painel WordPress e confira o MP4 recebido antes de publicar.

## Segurança

Repositório público, apenas código. Não incluir tokens, arquivos de mídia, credenciais da Meta ou segredos nos commits. Gatilho exclusivamente `workflow_dispatch`; runner com permissão contents: read. URLs de mídia limitadas ao domínio do Giro 67, redirecionamentos rejeitados. Nenhum acesso ao Terra de Heróis.

A logo é carregada do manifesto WordPress; o compositor desenha a identidade azul/vermelha do Giro 67 e usa uma geometria compartilhada para foto e vídeo. A moldura opaca da versão 1.0.0 não é utilizada como overlay. Trilha musical somente a partir da biblioteca autorizada do próprio Giro 67; sem faixa padrão externa. Vídeo com áudio original preserva esse áudio.

Adaptação do renderizador público do Terra de Heróis. O primeiro teste de ponta a ponta deve ser realizado com publicação automática desativada.

## Revisão editorial

Compositor próprio azul-marinho/vermelho, manchete ajustável, logo original, foto de origem em tamanho integral e layout compartilhado com vídeo. Codificação H.264 a 30 fps, CRF 18 (foto) ou 19 (vídeo), com limite de taxa e tamanho. A versão WordPress 1.0.1 acompanha a fila em tempo real e permite regenerar prévias ainda não enviadas. Renderizações antigas não são substituídas automaticamente. Não é possível recuperar detalhes ausentes em imagens de origem de baixa resolução.
