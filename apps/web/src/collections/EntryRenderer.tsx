"use client";

import { Box, Button, Collapse, Stack, Typography } from "@mui/material";
import { useId, useState, type ReactNode } from "react";
import type { DailyEntry } from "@/lib/api/types";

function MethodSection({ title, children }: { title: string; children: ReactNode }) {
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  return (
    <Box sx={{ borderTop: "1px solid", borderColor: "divider" }}>
      <Button
        id={`${id}-button`}
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        aria-controls={`${id}-content`}
        fullWidth
        sx={{ minHeight: 44, justifyContent: "space-between", textAlign: "left", px: 0 }}
      >
        {title}
        <Box component="span" aria-hidden="true" sx={{ ml: 2, fontSize: "1.25rem" }}>
          {expanded ? "−" : "+"}
        </Box>
      </Button>
      <Collapse id={`${id}-content`} in={expanded} unmountOnExit timeout={0}>
        <Box role="region" aria-labelledby={`${id}-button`} sx={{ pb: 1.5 }}>
          {children}
        </Box>
      </Collapse>
    </Box>
  );
}

function Method({ payload }: { payload: Extract<DailyEntry, { kind: "method" }>["payload"] }) {
  return (
    <Stack spacing={1.5}>
      <Typography
        variant="h2"
        component="h3"
        sx={{ fontSize: { xs: "1.4rem", md: "1.75rem" }, lineHeight: 1.3 }}
      >
        {payload.title}
      </Typography>
      <Typography sx={{ fontSize: "1.05rem", lineHeight: 1.55 }}>{payload.summary}</Typography>
      <Box>
        <MethodSection title="Comment faire">
          <Box component="ol" sx={{ m: 0, pl: 2.5, "& > li + li": { mt: 1 } }}>
            {payload.steps.map((step, index) => (
              <Typography component="li" key={index}>
                {step}
              </Typography>
            ))}
          </Box>
          {payload.source && (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>
              Référence : {payload.source}
            </Typography>
          )}
        </MethodSection>
        <MethodSection title="Un exemple">
          <Typography>{payload.example}</Typography>
        </MethodSection>
        {payload.pitfall && (
          <MethodSection title="Le piège à éviter">
            <Typography color="text.secondary">{payload.pitfall}</Typography>
          </MethodSection>
        )}
      </Box>
    </Stack>
  );
}

function Riddle({
  payload,
  actions,
}: {
  payload: Extract<DailyEntry, { kind: "riddle" }>["payload"];
  actions?: ReactNode;
}) {
  const [revealed, setRevealed] = useState(false);
  const [hintRevealed, setHintRevealed] = useState(false);
  const id = useId();
  return (
    <Stack spacing={{ xs: 1.5, md: 2 }}>
      <Typography
        variant="h2"
        component="h3"
        sx={{ fontSize: { xs: "1.25rem", md: "1.5rem" }, lineHeight: 1.4 }}
      >
        {payload.question}
      </Typography>
      <Stack direction="row" sx={{ gap: 1, flexWrap: "wrap" }}>
        <Button
          variant="outlined"
          onClick={() => setRevealed(!revealed)}
          aria-expanded={revealed}
          aria-controls={`${id}-answer`}
        >
          {revealed ? "Masquer la réponse" : "Voir la réponse"}
        </Button>
        {payload.hint && (
          <Button
            onClick={() => setHintRevealed(!hintRevealed)}
            aria-expanded={hintRevealed}
            aria-controls={`${id}-hint`}
          >
            {hintRevealed ? "Masquer l’indice" : "Voir l’indice"}
          </Button>
        )}
        {actions}
      </Stack>
      {payload.hint && (
        <Collapse id={`${id}-hint`} in={hintRevealed} unmountOnExit>
          <Typography color="text.secondary">{payload.hint}</Typography>
        </Collapse>
      )}
      <Collapse id={`${id}-answer`} in={revealed} unmountOnExit>
        <Typography>{payload.answer}</Typography>
      </Collapse>
    </Stack>
  );
}

export function EntryRenderer({ entry, actions }: { entry: DailyEntry; actions?: ReactNode }) {
  switch (entry.kind) {
    case "word":
      return (
        <Stack spacing={{ xs: 1.5, md: 2 }}>
          <Typography
            variant="h2"
            component="h3"
            sx={{ fontFamily: "Georgia, serif", fontSize: { xs: "2rem", md: "2.6rem" } }}
          >
            {entry.payload.term}
          </Typography>
          <Typography sx={{ fontSize: "1.05rem", lineHeight: 1.55 }}>
            {entry.payload.definition}
          </Typography>
          <Typography
            component="blockquote"
            color="text.secondary"
            sx={{
              m: 0,
              pl: 2,
              borderLeft: "2px solid",
              borderColor: "primary.main",
              fontStyle: "italic",
            }}
          >
            {entry.payload.example}
          </Typography>
        </Stack>
      );
    case "quote":
      return (
        <Stack spacing={{ xs: 1.5, md: 2 }}>
          <Typography
            component="blockquote"
            sx={{
              m: 0,
              fontFamily: "Georgia, serif",
              fontSize: { xs: "1.25rem", md: "1.65rem" },
              lineHeight: 1.5,
            }}
          >
            « {entry.payload.text} »
          </Typography>
          <Box>
            <Typography sx={{ fontWeight: 700 }}>{entry.payload.author}</Typography>
            {entry.payload.source && (
              <Typography color="text.secondary" variant="body2">
                {entry.payload.source}
              </Typography>
            )}
          </Box>
        </Stack>
      );
    case "riddle":
      return (
        <Riddle
          key={`${entry.collection_slug}-${entry.publication_date}`}
          payload={entry.payload}
          actions={actions}
        />
      );
    case "method":
      return (
        <Method
          key={`${entry.collection_slug}-${entry.publication_date}`}
          payload={entry.payload}
        />
      );
    default: {
      const exhaustive: never = entry;
      return exhaustive;
    }
  }
}
