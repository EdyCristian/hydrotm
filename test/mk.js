const XLSX=require('xlsx');
const rows=[
['Nr. crt.','Cod','Localitate','Adresa','Latitudine','Longitudine','Tip hidrant','Racord','Stare','Locatie aproximativa','Observatii','Coloana in plus'],
[1,'','timisoara','Str. Test 1',45.7550,21.2300,'subteran','B','func','','test zecimal','x'],
[2,'','Timișoara','Str. Test 2',`45°45'20.5"N`,`21°13'40.2"E`,'suprateran','racord C','nu merge','da','gms',''],
[3,'','Timișoara','Str. Test 3',479605.25,206585.84,'subteran','A','ok','','stereo70',''],
[4,'','Timișoara','Str. Test 4',21.2400,45.7600,'sub','B','verif. 2023','','inversat',''],
[5,'TM-0001','','','','','','','defect','','actualizare stare',''],
[6,'','Giroc','Lac de test',45.7000,21.2400,'lac','','functional','','sursa naturala',''],
[7,'','Timișoara','fara coordonate','','','subteran','B','ok','','',''],
[8,'TM 0001','Timișoara','dublura ID',45.7551,21.2301,'subteran','B','ok','','',''],
[9,'','Timișoara','departe',44.4,26.1,'subteran','B','ok','','',''],
[10,'','Timișoara','Str. Test 1 dublura',45.75501,21.23001,'subteran','B','','','',''],
];
const wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,XLSX.utils.aoa_to_sheet(rows),'Hidranti');
XLSX.writeFile(wb,__dirname+'/test-import.xlsx');console.log('ok');

// Excel în formatul real (D1 + D2 + foi de lucru), cu date fictive
const H=['ID','Localitate','Adresă','Latitudine','Longitudine','Tip','Racord A','Racord B','Racord C','Stare','Locație aproximativă','Acces autospecială','Observații','Poze','Rând în Word','Valori originale în Word','Notă verificare'];
const d1=[H,
['TM-0001','Timișoara','Str. Test D1 nr. 1',45.7601,21.2301,'Hidrant suprateran',1,2,0,'funcțional','','','','',1,'x',''],
['TM-0002','Timișoara','Str. Test D1 nr. 2',45.7602,21.2302,'Hidrant subteran',1,0,0,'defect','da','','Blocat','',2,'x','verificat'],
['TM-0003','Timișoara','Str. Test D1 nr. 3',45.7603,21.2303,'Hidrant suprateran',0,0,2,'funcțional','','','','',3,'x',''],
['TM-0004','Timișoara','Str. Test D1 nr. 4',45.7604,21.2304,'Hidrant','','','','neverificat','','','','',4,'x',''],
['TM-0005','Timișoara','Str. Test D1 fără coordonate','','','Hidrant subteran',0,1,0,'funcțional','','','','',5,'',''],
['TM-0006','Timișoara','Str. Test D1 nr. 6',45.7606,21.2306,'Hidrant subteran',0,0,0,'funcțional','','','','',6,'x',''],
['TM-0007','Timișoara','Str. Test D1 nr. 7',45.7607,21.2307,'Hidrant subteran','?',1,0,'funcțional','','','','',7,'x','']];
const d2=[H,
['TM-0101','Timișoara','Str. Test D2 nr. 1',45.7101,21.2101,'Hidrant suprateran',0,2,0,'defect','','','necunoscut','',1,'x',''],
['GIR-0001','Giroc','Str. Test Giroc nr. 1',45.6951,21.2361,'Hidrant suprateran',1,2,0,'funcțional','da','','','',2,'x',''],
['TM-0002','Timișoara','Dublură ID din D1',45.7102,21.2102,'Hidrant subteran',1,0,0,'funcțional','','','','',3,'x',''],
['','Timișoara','Str. Test D2 fără ID',45.7103,21.2103,'Hidrant subteran',0,1,0,'funcțional','','','','',4,'x','']];
const wb2=XLSX.utils.book_new();
XLSX.utils.book_append_sheet(wb2,XLSX.utils.aoa_to_sheet([['Legendă test'],['Ce importă aplicația']]),'Legendă');
XLSX.utils.book_append_sheet(wb2,XLSX.utils.aoa_to_sheet(d1),'D1');
XLSX.utils.book_append_sheet(wb2,XLSX.utils.aoa_to_sheet(d2),'D2');
XLSX.utils.book_append_sheet(wb2,XLSX.utils.aoa_to_sheet([['Grup','ID','Sursă','Adresă','Stare','Tip','Observații','Distanță față de pereche','Decizie'],[1,'TM-0001','D1','altă adresă','defect','Hidrant','','x','păstrat']]),'Hidranți apropiați');
XLSX.utils.book_append_sheet(wb2,XLSX.utils.aoa_to_sheet([['ID','Sursă','Rând în Word','Adresă','Problemă','Ce am făcut'],['TM-0003','D1',3,'altă adresă','x','y']]),'De verificat');
XLSX.writeFile(wb2,__dirname+'/test-format-real.xlsx');console.log('ok format real');
