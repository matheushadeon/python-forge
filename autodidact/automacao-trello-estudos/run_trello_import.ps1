$files = 23| ForEach-Object {
     "idiomas_lote_{0:D2}.json" -f $_ 
}`

foreach ($file in $files) {
    
    Write-Host "`nImporting: $file" -Foregroundcolor Cyan
        python ./trello_import.py $file
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed Importing: $file" -Foregroundcolor Red
        break
    }

    else {
     Write-Host "Sucelly Importing: $file" -Foregroundcolor Green
    }
}