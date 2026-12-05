import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EntryRenderer } from "./EntryRenderer";

const base = { collection_slug: "test", publication_date: "2026-11-04" };
const method = {
  ...base,
  kind: "method" as const,
  payload: {
    title: "Une méthode de test",
    summary: "Une idée courte.",
    steps: ["Choisir une action.", "Lui réserver un créneau."],
    example: "Un exemple de test.",
    pitfall: "Une limite à connaître.",
    source: "Une référence de test.",
  },
};

describe("rendu par kind", () => {
  it("garde la méthode synthétique et déplie ses passages indépendamment", async () => {
    render(<EntryRenderer entry={method} />);
    expect(screen.getByText(method.payload.title)).toBeVisible();
    expect(screen.getByText(method.payload.summary)).toBeVisible();
    expect(screen.queryByText(method.payload.steps[0])).not.toBeInTheDocument();
    expect(screen.queryByText(method.payload.example)).not.toBeInTheDocument();
    const how = screen.getByRole("button", { name: "Comment faire" });
    expect(how).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(how);
    expect(how).toHaveAttribute("aria-expanded", "true");
    expect(document.getElementById(how.getAttribute("aria-controls")!)).toHaveTextContent(
      method.payload.steps[0],
    );
    expect(screen.getByRole("list")).toHaveTextContent(method.payload.steps[1]);
    expect(screen.queryByText(method.payload.example)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Un exemple" }));
    fireEvent.click(screen.getByRole("button", { name: "Le piège à éviter" }));
    expect(screen.getByText(method.payload.example)).toBeVisible();
    expect(screen.getByText(method.payload.pitfall)).toBeVisible();
    fireEvent.click(how);
    await waitFor(() =>
      expect(screen.queryByText(method.payload.steps[0])).not.toBeInTheDocument(),
    );
    expect(screen.getByText(method.payload.example)).toBeVisible();
  });
  it("replie les passages d’une méthode lorsque la date ou la collection change", () => {
    const { rerender } = render(<EntryRenderer entry={method} />);
    fireEvent.click(screen.getByRole("button", { name: "Un exemple" }));
    rerender(<EntryRenderer entry={{ ...method, publication_date: "2026-11-05" }} />);
    expect(screen.queryByText(method.payload.example)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Un exemple" }));
    rerender(
      <EntryRenderer
        entry={{ ...method, collection_slug: "autre", publication_date: "2026-11-05" }}
      />,
    );
    expect(screen.queryByText(method.payload.example)).not.toBeInTheDocument();
  });
  it("omet les passages facultatifs absents et échappe le texte des méthodes", () => {
    render(
      <EntryRenderer
        entry={{
          ...method,
          payload: { ...method.payload, pitfall: null, source: null, steps: ["<img src=x />"] },
        }}
      />,
    );
    expect(screen.queryByRole("button", { name: "Le piège à éviter" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Comment faire" }));
    expect(screen.getByText("<img src=x />")).toBeVisible();
    expect(document.querySelector("img")).toBeNull();
    expect(screen.queryByText(/Référence/)).not.toBeInTheDocument();
  });
  it("présente un mot sans interpréter son contenu comme du HTML", () => {
    render(
      <EntryRenderer
        entry={{
          ...base,
          kind: "word",
          payload: {
            term: "<script>alert(1)</script>",
            definition: "Définition",
            example: "Exemple",
          },
        }}
      />,
    );
    expect(screen.getByText("<script>alert(1)</script>")).toBeInTheDocument();
    expect(document.querySelector("script")).toBeNull();
  });
  it("présente une citation avec son auteur et sa source", () => {
    render(
      <EntryRenderer
        entry={{
          ...base,
          kind: "quote",
          payload: {
            text: "Cultiver notre jardin.",
            author: "Voltaire",
            source: "Candide",
          },
        }}
      />,
    );
    expect(screen.getByText("Voltaire")).toBeInTheDocument();
    expect(screen.getByText("Candide")).toBeInTheDocument();
  });
  it("révèle la réponse de la devinette sur demande", () => {
    render(
      <EntryRenderer
        entry={{
          ...base,
          kind: "riddle",
          payload: {
            question: "Qui monte ?",
            answer: "Un escalier",
            hint: "Dans la maison",
          },
        }}
      />,
    );
    expect(screen.queryByText("Dans la maison")).not.toBeInTheDocument();
    expect(screen.queryByText("Un escalier")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Voir la réponse" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
    fireEvent.click(screen.getByRole("button", { name: "Voir la réponse" }));
    expect(screen.getByRole("button", { name: "Masquer la réponse" })).toHaveAttribute(
      "aria-expanded",
      "true",
    );
    expect(screen.getByText("Un escalier")).toBeVisible();
    expect(screen.queryByText("Dans la maison")).not.toBeInTheDocument();
  });
  it("affiche et masque l’indice indépendamment de la réponse, puis le réinitialise pour une autre énigme", async () => {
    const entry = {
      ...base,
      kind: "riddle" as const,
      payload: { question: "Qui monte ?", answer: "Un escalier", hint: "Dans la maison" },
    };
    const { rerender } = render(<EntryRenderer entry={entry} />);
    const button = screen.getByRole("button", { name: "Voir l’indice" });
    expect(button).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(button);
    expect(screen.getByText("Dans la maison")).toBeVisible();
    expect(document.getElementById(button.getAttribute("aria-controls")!)).toHaveTextContent(
      "Dans la maison",
    );
    expect(button).toHaveAttribute("aria-expanded", "true");
    expect(screen.queryByText("Un escalier")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Masquer l’indice" }));
    await waitFor(() => expect(screen.queryByText("Dans la maison")).not.toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "Voir l’indice" }));
    rerender(<EntryRenderer entry={{ ...entry, publication_date: "2026-11-05" }} />);
    expect(screen.queryByText("Dans la maison")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Voir l’indice" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });
  it("ne propose pas d’indice quand l’énigme n’en a pas", () => {
    render(
      <EntryRenderer
        entry={{
          ...base,
          kind: "riddle",
          payload: { question: "Qui monte ?", answer: "Un escalier", hint: null },
        }}
      />,
    );
    expect(screen.queryByRole("button", { name: /indice/ })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Voir la réponse" })).toBeVisible();
  });
});
