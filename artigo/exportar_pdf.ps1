# Exporta Artigo.docx para Artigo.pdf usando o Word instalado.
#   powershell -ExecutionPolicy Bypass -File artigo\exportar_pdf.ps1
# Trabalha em uma cópia temporária: o Word às vezes trava ao exportar direto na pasta do projeto.
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$copia = Join-Path $env:TEMP ("artigo_" + [guid]::NewGuid().ToString("N"))
Copy-Item (Join-Path $pasta 'Artigo.docx') "$copia.docx"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$doc = $word.Documents.Open("$copia.docx", $false, $true)
$doc.ExportAsFixedFormat("$copia.pdf", 17)
"paginas: " + $doc.ComputeStatistics(2)
$doc.Close($false)
$word.Quit()
Move-Item "$copia.pdf" (Join-Path $pasta 'Artigo.pdf') -Force
Remove-Item "$copia.docx"
