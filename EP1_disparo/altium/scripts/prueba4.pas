{ Prueba 4: cuando es valida la caja (BoundingRectangle) de un texto de trazo recien creado.
  Variantes: sin registrar, registrado (DispatchMessage), registrado + GraphicallyInvalidate, sin UseTTFonts. }

Var
  Log : TStringList;
  Board : IPCB_Board;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile('C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba4_log.txt');
End;

Function Caja(T : IPCB_Text) : String;
Var
  R : TCoordRect;
Begin
  R := T.BoundingRectangle;
  Result := FloatToStr(CoordToMMs(R.Left - T.XLocation)) + '..' + FloatToStr(CoordToMMs(R.Right - T.XLocation)) + ' x ' +
            FloatToStr(CoordToMMs(R.Bottom - T.YLocation)) + '..' + FloatToStr(CoordToMMs(R.Top - T.YLocation));
End;

Function Nuevo(ConTTF : Boolean) : IPCB_Text;
Var
  T : IPCB_Text;
Begin
  T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  T.Text := 'ARMADO';
  T.Layer := eTopOverlay;
  If ConTTF Then T.UseTTFonts := False;
  T.Size := MMsToCoord(0.9);
  T.Width := MMsToCoord(0.15);
  T.Rotation := 0;
  T.MirrorFlag := False;
  T.XLocation := MMsToCoord(60);
  T.YLocation := MMsToCoord(40);
  Result := T;
End;

Procedure Prueba4;
Var
  T : IPCB_Text;
Begin
  Log := TStringList.Create;
  Escribir('inicio');
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR sin placa'); Exit; End;
  Escribir('placa ' + Board.FileName);
  PCBServer.PreProcess;
  T := Nuevo(True);
  Escribir('a) antes de agregar: ' + Caja(T));
  Board.AddPCBObject(T);
  Escribir('b) agregado sin registrar: ' + Caja(T));
  Board.DispatchMessage(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, T.I_ObjectAddress);
  Escribir('c) registrado: ' + Caja(T));
  T.GraphicallyInvalidate;
  Escribir('d) + GraphicallyInvalidate: ' + Caja(T));
  Board.RemovePCBObject(T);
  T := Nuevo(False);
  Board.AddPCBObject(T);
  Escribir('e) sin UseTTFonts, agregado: ' + Caja(T));
  Board.RemovePCBObject(T);
  PCBServer.PostProcess;
  Escribir('fin');
End;
