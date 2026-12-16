
import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { BACKEND_URL } from "@/lib/backend";

export async function PATCH(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const cookieStore = await cookies();
  const token = cookieStore.get("access_token")?.value;

  if (!token) {
    return NextResponse.json(
      { detail: "Não autenticado" },
      { status: 401 }
    );
  }

  try {
    const { id } = await params;
    const body = await request.json();

    const response = await fetch(
      `${BACKEND_URL}/recorrencias/${encodeURIComponent(id)}/status`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(body),
      }
    );

    const dados = await response.json();

    return NextResponse.json(dados, {
      status: response.status,
    });
  } catch (error) {
    console.error("Erro ao alterar recorrência:", error);

    return NextResponse.json(
      {
        detail: "Não foi possível alterar o status.",
      },
      { status: 500 }
    );
  }
}
