{ Genera la biblioteca de huellas EP1_disparo.PcbLib desde huellas_ep1.txt (generar_altium.py):
  una huella por patron, en orientacion canonica alrededor del origen. Patron de creacion tomado del
  script oficial SPI_Cleanup_LPW_Footprint (OpenNewDocument('PCBLIB'), CreatePCBLibComp,
  RegisterComponent, AddPCBObject + SendMessageToRobots). }

Const
  CARPETA = 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\';

Var
  Log     : TStringList;
  Campos  : TStringList;
  Lib     : IPCB_Library;
  Fp      : IPCB_LibComponent;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile(CARPETA + 'pruebas\biblioteca_log.txt');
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

Function Capa(S : String) : Integer;
Begin
  If S = 'T' Then Result := eTopLayer
  Else If S = 'B' Then Result := eBottomLayer
  Else If S = 'TO' Then Result := eTopOverlay
  Else If S = 'BO' Then Result := eBottomOverlay
  Else If S = 'M13' Then Result := eMechanical13
  Else If S = 'M15' Then Result := eMechanical15
  Else Result := eNoLayer;
End;

Procedure Agregar(O : IPCB_Primitive);
Begin
  Fp.AddPCBObject(O);
  PCBServer.SendMessageToRobots(Fp.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
End;

Procedure HacerPad;
Var
  Pad : IPCB_Pad;
  Sh  : Integer;
Begin
  If F(4) = 'S' Then Sh := eRectangular
  Else If F(4) = 'RR' Then Sh := eRoundedRectangular
  Else Sh := eRounded;
  Pad := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
  Pad.Mode := ePadMode_Simple;
  Pad.Layer := eMultiLayer;
  Pad.X := N(2);
  Pad.Y := N(3);
  Pad.TopShape := Sh;  Pad.MidShape := Sh;  Pad.BotShape := Sh;
  Pad.TopXSize := N(5);  Pad.TopYSize := N(6);
  Pad.MidXSize := N(5);  Pad.MidYSize := N(6);
  Pad.BotXSize := N(5);  Pad.BotYSize := N(6);
  If Sh = eRoundedRectangular Then
  Begin
    Pad.SetState_StackCRPctOnLayer(eTopLayer, N(7));
    Pad.SetState_StackCRPctOnLayer(eMidLayer1, N(7));
    Pad.SetState_StackCRPctOnLayer(eBottomLayer, N(7));
  End;
  Pad.HoleSize := N(8);
  Pad.Plated := (N(9) = 1);
  Pad.Rotation := N(10) / 1000;
  Pad.Name := F(1);
  Agregar(Pad);
End;

Procedure HacerPista;
Var
  T : IPCB_Track;
Begin
  T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
  T.Layer := Capa(F(1));
  T.X1 := N(2);  T.Y1 := N(3);  T.X2 := N(4);  T.Y2 := N(5);
  T.Width := N(6);
  Agregar(T);
End;

Procedure HacerArco;
Var
  A : IPCB_Arc;
Begin
  A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
  A.Layer := Capa(F(1));
  A.XCenter := N(2);
  A.YCenter := N(3);
  A.Radius := N(4);
  A.StartAngle := N(5) / 1000;
  A.EndAngle := N(6) / 1000;
  A.LineWidth := N(7);
  Agregar(A);
End;

Procedure HacerRegion;
Var
  R : IPCB_Region;
  K : IPCB_Contour;
  I : Integer;
Begin
  R := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
  K := PCBServer.PCBContourFactory;
  For I := 0 To N(2) - 1 Do
    K.AddPoint(N(3 + 2 * I), N(4 + 2 * I));
  R.SetOutlineContour(K);
  R.Layer := Capa(F(1));
  Agregar(R);
End;

Procedure GenerarBiblioteca;
Var
  Lineas : TStringList;
  I      : Integer;
  Doc    : IServerDocument;
  It     : IPCB_LibraryIterator;
  Viejo  : IPCB_LibComponent;
  Cmd    : String;
  Cnt    : Integer;
Begin
  Log := TStringList.Create;
  Campos := TStringList.Create;
  Escribir('inicio');
  Lineas := TStringList.Create;
  Lineas.LoadFromFile(CARPETA + 'huellas_ep1.txt');
  Doc := Client.OpenNewDocument('PCBLIB', CARPETA + 'EP1_disparo.PcbLib', '', False);
  Client.ShowDocument(Doc);
  Lib := PCBServer.GetCurrentPCBLibrary;
  If Lib = Nil Then Begin Escribir('ERROR: sin biblioteca'); Exit; End;
  { una biblioteca nueva trae una huella vacia (PCBCOMPONENT_1): se quita al final }
  It := Lib.LibraryIterator_Create;
  It.SetState_FilterAll;
  Viejo := It.FirstPCBObject;
  Lib.LibraryIterator_Destroy(It);
  PCBServer.PreProcess;
  Cnt := 0;
  For I := 0 To Lineas.Count - 1 Do
  Begin
    If (Length(Lineas.Strings[I]) > 0) And (Copy(Lineas.Strings[I], 1, 1) <> '#') Then
    Begin
      Partir(Lineas.Strings[I]);
      Cmd := F(0);
      If Cmd = 'FP' Then
      Begin
        Fp := PCBServer.CreatePCBLibComp;
        Fp.Name := F(1);
        Fp.Description := F(2);
        Lib.RegisterComponent(Fp);
      End
      Else If Cmd = 'PAD' Then HacerPad
      Else If Cmd = 'CTRK' Then HacerPista
      Else If Cmd = 'CARC' Then HacerArco
      Else If Cmd = 'CREG' Then HacerRegion
      Else If Cmd = 'ENDFP' Then
      Begin
        PCBServer.SendMessageToRobots(Lib.Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Fp.I_ObjectAddress);
        Inc(Cnt);
      End
      Else If Cmd = 'FIN' Then Escribir('huellas creadas: ' + IntToStr(Cnt))
      Else Escribir('AVISO: orden desconocida ' + Cmd);
    End;
  End;
  If Viejo <> Nil Then Lib.RemoveComponent(Viejo);
  PCBServer.PostProcess;
  Lib.Board.ViewManager_FullUpdate;
  Escribir('guardando');
  Doc.DoFileSave('PcbLib');
  Escribir('fin');
End;
