Procedure Hola;
Var L : TStringList;
Begin
  L := TStringList.Create;
  L.Add('hola');
  L.Add('fin');
  L.SaveToFile('C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\hola_log.txt');
End;
