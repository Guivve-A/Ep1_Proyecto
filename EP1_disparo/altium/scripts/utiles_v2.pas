{ Utilidades para el flujo de Altium de EP1:
  CrearPlantilla: PcbDoc vacio (plantilla_vacia.PcbDoc) para regenerar la placa sin dialogos.
  CerrarEP1: cierra EP1_disparo.PcbDoc y EP1_disparo.PcbLib si estan abiertos (para reescribirlos). }

Const
  CARPETA = 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\';

Var
  Log : TStringList;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile(CARPETA + 'pruebas\utiles_log.txt');
End;

Procedure CrearPlantilla;
Var
  Doc : IServerDocument;
  Ok  : Boolean;
Begin
  Log := TStringList.Create;
  Escribir('inicio plantilla');
  Doc := Client.OpenNewDocument('PCB', CARPETA + 'plantilla_vacia.PcbDoc', '', False);
  Client.ShowDocument(Doc);
  Escribir('documento nuevo abierto');
  Ok := Doc.DoFileSave('PcbDoc');
  Escribir('DoFileSave(PcbDoc)=' + BoolToStr(Ok) + ' existe=' + BoolToStr(FileExists(CARPETA + 'plantilla_vacia.PcbDoc')));
  Client.CloseDocument(Doc);
  Escribir('fin');
End;

Procedure CerrarUno(Ruta : String);
Var
  Doc : IServerDocument;
Begin
  Doc := Client.GetDocumentByPath(Ruta);
  If Doc <> Nil Then
  Begin
    Client.CloseDocument(Doc);
    Escribir('cerrado ' + Ruta);
  End
  Else Escribir('no estaba abierto ' + Ruta);
End;

Procedure CerrarEP1;
Begin
  Log := TStringList.Create;
  Escribir('inicio cerrar');
  CerrarUno(CARPETA + 'EP1_disparo.PcbDoc');
  CerrarUno(CARPETA + 'EP1_disparo.PcbLib');
  Escribir('fin');
End;
