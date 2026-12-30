# Introduction to GitHub

_Get started using GitHub in less than an hour._

## Welcome

People use GitHub to build some of the most advanced technologies in the world. Whether you’re visualizing data or building a new game, there’s a whole community and set of tools on GitHub that can help you do it even better. GitHub Skills’ “Introduction to GitHub” exercise guides you through everything you need to start contributing in less than an hour.

- **Who is this for**: New developers, new GitHub users, and students.
- **What you'll learn**: We'll introduce repositories, branches, commits, and pull requests.
- **What you'll build**: We'll make a short Markdown file you can use as your [profile README](https://docs.github.com/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme).
- **Prerequisites**: None. This exercise is a great introduction for your first day on GitHub.
- **How long**: This exercise takes less than one hour to complete.

In this exercise, you will:

1. Create a branch
2. Commit a file
3. Open a pull request
4. Merge your pull request

### How to start this exercise

Simply copy the exercise to your account, then give your favorite Octocat (Mona) **about 20 seconds** to prepare the first lesson, then **refresh the page**.

[![](https://img.shields.io/badge/Copy%20Exercise-%E2%86%92-1f883d?style=for-the-badge&logo=github&labelColor=197935)](https://github.com/new?template_owner=skills&template_name=introduction-to-github&owner=%40me&name=skills-introduction-to-github&description=Exercise:+Introduction+to+GitHub&visibility=public)

<details>
<summary>Having trouble? 🤷</summary><br/>

When copying the exercise, we recommend the following settings:

- For owner, choose your personal account or an organization to host the repository.

- We recommend creating a public repository, since private repositories will use Actions minutes.

If the exercise isn't ready in 20 seconds, please check the [Actions](../../actions) tab.

- Check to see if a job is running. Sometimes it simply takes a bit longer.

- If the page shows a failed job, please submit an issue. Nice, you found a bug! 🐛

</details>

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

&copy; 2026 GitHub &bull; [Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/code_of_conduct.md) &bull; [MIT License](https://gh.io/mit)
