# Introduction to GitHub

<img src="https://octodex.github.com/images/Professortocat_v2.png" align="right" height="200px" />

Hey madnato!

Mona here. I'm done preparing your exercise. Hope you enjoy! 💚

Remember, it's self-paced so feel free to take a break! ☕️

[![](https://img.shields.io/badge/Go%20to%20Exercise-%E2%86%92-1f883d?style=for-the-badge&logo=github&labelColor=197935)](https://github.com/madnato/skills-introduction-to-github/issues/2)

## Portal de recebimento de atestados

O repositório também inclui um portal local para funcionários enviarem atestados e para o RH consultá-los.

### Executar

Requer Python 3.9 ou superior; não há dependências externas.

```bash
python3 app.py
```

Acesse `http://127.0.0.1:8000`. Os arquivos e os dados dos envios são gravados na pasta `data/`, que não é servida publicamente e está excluída do Git. O portal aceita PDF, JPG e PNG de até 10 MB.

Configure `HR_USERNAME` e `HR_PASSWORD` para permitir que o RH acesse `http://127.0.0.1:8000/admin` e baixe os documentos. Sem essas variáveis, o acesso administrativo é desabilitado.

### Dados sensíveis

Atestados contêm dados de saúde. Este exemplo é local e não substitui uma solução de produção: não o exponha diretamente à internet nem a uma rede compartilhada. Para uso real, configure acesso por HTTPS, autenticação corporativa, permissões e retenção compatíveis com as políticas da empresa e a legislação aplicável. Proteja também os backups e o disco onde `data/` é armazenada.

---

&copy; 2025 GitHub &bull; [Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/code_of_conduct.md) &bull; [MIT License](https://gh.io/mit)

