{ Prueba 5: reproduce Alinear de generar_ep1_v2 sobre una orden real (texto POT) y registra cada valor. }

Var
  Log    : TStringList;
  Campos : TStringList;
  Board  : IPCB_Board;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile('C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba5_log.txt');
End;

Procedure Partir(Linea : String);
Var
  P : Integer;
Begin
  Campos.Clear;
  P := Pos('|', Linea);
  While P > 0 Do
  Begin
    Campos.Add(Copy(Linea, 1, P - 1));
    Linea := Copy(Linea, P + 1, Length(Linea));
    P := Pos('|', Linea);
  End;
  Campos.Add(Linea);
End;

Function F(I : Integer) : String;
Begin
  Result := Campos.Strings[I];
End;

Function N(I : Integer) : Integer;
Begin
  Result := StrToInt(Campos.Strings[I]);
End;

Procedure Propiedades(T : IPCB_Text);
Begin
  T.Layer := eTopOverlay;
  T.UseTTFonts := False;
  T.Size := N(5);
  T.Width := N(6);
  T.Rotation := N(7) / 1000;
  T.MirrorFlag := (N(8) = 1);
  T.XLocation := N(3);
  T.YLocation := N(4);
End;

Procedure Prueba5;
Var
  M  : IPCB_Text;
  R  : TCoordRect;
  X, Y, A, B : Integer;
Begin
  Log := TStringList.Create;
  Campos := TStringList.Create;
  Escribir('inicio');
  Board := PCBServer.GetCurrentPCBBoard;
  Partir('TXT|TO|POT|14937008|13464567|354331|59055|0|0|1|center|14386108|15487907');
  Escribir('campos=' + IntToStr(Campos.Count) + ' F2=' + F(2) + ' N3=' + IntToStr(N(3)) + ' N5=' + IntToStr(N(5)));
  M := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  M.Text := F(2);
  Propiedades(M);
  Escribir('M antes: X=' + IntToStr(M.XLocation) + ' Y=' + IntToStr(M.YLocation) + ' size=' + IntToStr(M.Size));
  Board.AddPCBObject(M);
  R := M.BoundingRectangle;
  Escribir('R: L=' + IntToStr(R.Left) + ' R=' + IntToStr(R.Right) + ' B=' + IntToStr(R.Bottom) + ' T=' + IntToStr(R.Top));
  A := R.Left + R.Right;
  B := A Div 2;
  Escribir('L+R=' + IntToStr(A) + ' (L+R) Div 2=' + IntToStr(B) + ' menos X=' + IntToStr(B - M.XLocation));
  X := N(3) - ((R.Left + R.Right) Div 2 - M.XLocation);
  Y := N(4) - ((R.Bottom + R.Top) Div 2 - M.YLocation);
  Escribir('X=' + IntToStr(X) + ' Y=' + IntToStr(Y) + ' (objetivo centro ' + IntToStr(N(3)) + ',' + IntToStr(N(4)) + ')');
  Board.RemovePCBObject(M);
  Escribir('fin');
End;
