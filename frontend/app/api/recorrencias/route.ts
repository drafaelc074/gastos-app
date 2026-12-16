
import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { BACKEND_URL } from "@/lib/backend";

export async function POST(request: Request) {
  const cookieStore = await cookies();
  const token = cookieStore.get("access_token")?.value;

  if (!token) {
    return NextResponse.json(
      { detail: "Não autenticado" },
      { status: 401 }
    );
  }

  try {
    const body = await request.json();

    const response = await fetch(
      `${BACKEND_URL}/recorrencias`,
      {
        method: "POST",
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
    console.error("Erro ao cadastrar recorrência:", error);

    return NextResponse.json(
      { detail: "Não foi possível cadastrar a recorrência." },
      { status: 500 }
    );
  }
}

export async function GET(request: Request) {
  const cookieStore = await cookies();
  const token = cookieStore.get("access_token")?.value;

  if (!token) {
    return NextResponse.json(
      { detail: "Não autenticado" },
      { status: 401 }
    );
  }

  try {
    const { searchParams } = new URL(request.url);
    const ativa = searchParams.get("ativa");

    const params = new URLSearchParams();

    if (ativa !== null) {
      params.set("ativa", ativa);
    }

    const query = params.toString();

    const url = `${BACKEND_URL}/recorrencias${
      query ? `?${query}` : ""
    }`;

    const response = await fetch(url, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      cache: "no-store",
    });

    const dados = await response.json();

    return NextResponse.json(dados, {
      status: response.status,
    });
  } catch (error) {
    console.error("Erro ao listar recorrências:", error);

    return NextResponse.json(
      { detail: "Não foi possível listar as recorrências." },
      { status: 500 }
    );
  }
}
