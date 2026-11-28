# Agendamento Elite Futevôlei

O projeto reserva aulas K3+ às 21h. Segunda no Itacorubi. Terça, quarta e quinta na Santa Mônica.

## Instalação em outro PC

Copie `aula_ftv.py`, `instalar_agendamento.ps1`, `requirements.txt`, `.env.example`, `.gitignore` e este README. Cada pessoa cria o próprio `.venv` e `.env` no seu PC. O `.env` e os logs da instalação original ficam no PC de origem.

O outro computador precisa de Python 3.10 ou superior, com o comando `python` disponível, e do fuso de Brasília no Windows.

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Preencha FTV_EMAIL e FTV_PASSWORD com o e-mail e a senha da sua própria conta no portal. Use aspas simples se a senha contiver espaços ou #.

Teste a consulta e a checagem de reservas existentes para uma data futura, sem agendar:

```powershell
.\.venv\Scripts\python.exe aula_ftv.py --data 2026-11-30
```

## Agendador de Tarefas do Windows

Depois de validar o teste, instale a tarefa:

```powershell
.\instalar_agendamento.ps1
```

Confira a próxima execução:

```powershell
Get-ScheduledTaskInfo -TaskName 'Elite Futevolei' |
    Select-Object NextRunTime, LastRunTime, LastTaskResult
```

`LastTaskResult` igual a `267011` indica que a tarefa ainda não rodou. A tarefa inicia às 23h59 de sábado a terça, faz login e espera a meia-noite de Brasília para reservar a aula do dia seguinte.

Deixe o computador ligado, com internet e a sessão do usuário aberta. Pode bloquear a tela com `Win + L` e o monitor pode apagar. Em suspensão, a execução depende dos temporizadores de ativação do Windows. O resultado fica em `aula_ftv.log`. Para desativar, abra o Agendador de Tarefas e desabilite **Elite Futevolei**.

## Aula avulsa na Bardal

Para consultar a turma K3+ das 10h15, informe a data da aula:

```powershell
.\.venv\Scripts\python.exe aula_ftv.py --bardal --data 2026-11-27
```

Acrescente `--reservar` ao mesmo comando para enviar uma reserva real. A opção
avulsa usa a mesma checagem de reserva existente e não altera a tarefa semanal.

