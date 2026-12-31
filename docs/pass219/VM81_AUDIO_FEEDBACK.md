# Pass 170 audio feedback and VM81 admission

The local controller consumes one previously approved I179 receipt as evidence
for the existing ethical action tick. Invoking the audio route still performs
only its auxiliary operation. It never initiates a tick.

The controller owner independently approves an ActionCandidate with action_id
`public.audio_language.feedback.run`, effective scope containing
`pass170.audio_language.feedback`, originating_context equal to the stored
receipt_hash72, and authority_source_ids including both approved
binding_hash72 and harmonic_time_audio_ecc_digest72. Keep the original
authority references as well. Do not derive approval from an incoming request.

Supply the scoped HHS-Capability header through audio_authorization on
construction or recover. The existing Pass 170 transport reads the configured
semantic database and verifies the token through Pass 190. It checks the
stored receipt and its references, and runs native replay without training.
The original principal must match. The controller checks the stored ECC
commitment against the approval and both native boundaries before staging.
It commits the three evidence identifiers under admission_binding.pass170_audio_feedback.
The token is retained in controller memory only. Restart requires a valid
capability for the same principal and access to the original auxiliary store.
The replay token may be renewed without changing historical commitments.

This edge verifies receipt evidence. It does not regenerate a waveform,
authorize a public mutation, or issue a Hash216 continuation.
